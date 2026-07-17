import { environment } from "@raycast/api";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { access, copyFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { createConnection } from "node:net";
import path from "node:path";
import type { RuntimeHealth, RuntimeInstallation, SpeakOptions, SpeakResult } from "./types";
import { getActiveVoice, getDefaultSpeed, getPreferences, getServicePort } from "./settings";

const REQUEST_TIMEOUT_MS = 120_000;
const SERVICE_VERSION = "0.2.0";
let runtimeStartPromise: Promise<RuntimeHealth> | null = null;

function runtimeDirectory() {
  return path.join(environment.supportPath, "kokoro-runtime");
}

function venvPython(directory: string) {
  return process.platform === "win32"
    ? path.join(directory, ".venv", "Scripts", "pythonw.exe")
    : path.join(directory, ".venv", "bin", "python");
}

export function getRuntimeInstallation(): RuntimeInstallation {
  const directory = runtimeDirectory();
  return {
    ready: false,
    runtimeDirectory: directory,
    pythonExecutable: venvPython(directory),
    serverScript: path.join(directory, "kokoro_server.py"),
    modelFile: path.join(directory, "models", "kokoro-v1.0.int8.onnx"),
    voicesFile: path.join(directory, "models", "voices-v1.0.bin"),
    manifestFile: path.join(directory, "runtime.json"),
    authTokenFile: path.join(directory, "auth-token"),
  };
}

async function exists(file: string) {
  try {
    await access(file);
    return true;
  } catch {
    return false;
  }
}

export async function inspectRuntime(): Promise<RuntimeInstallation> {
  const installation = getRuntimeInstallation();
  installation.ready = (
    await Promise.all([
      exists(installation.pythonExecutable),
      exists(installation.serverScript),
      exists(installation.modelFile),
      exists(installation.voicesFile),
      exists(installation.manifestFile),
    ])
  ).every(Boolean);
  return installation;
}

async function readAuthToken(): Promise<string | null> {
  try {
    const token = (await readFile(getRuntimeInstallation().authTokenFile, "utf8")).trim();
    return /^[a-f0-9]{64}$/.test(token) ? token : null;
  } catch {
    return null;
  }
}

async function ensureAuthToken(): Promise<string> {
  const existing = await readAuthToken();
  if (existing) return existing;

  const installation = getRuntimeInstallation();
  await mkdir(installation.runtimeDirectory, { recursive: true });
  const token = randomBytes(32).toString("hex");
  try {
    await writeFile(installation.authTokenFile, token, { encoding: "utf8", mode: 0o600, flag: "wx" });
    return token;
  } catch (error) {
    const racedToken = await readAuthToken();
    if (racedToken) return racedToken;
    throw error;
  }
}

async function request<T>(pathname: string, init?: RequestInit, timeoutMs = REQUEST_TIMEOUT_MS): Promise<T> {
  const token = await readAuthToken();
  if (!token) throw new Error("Kokoro runtime authentication is not initialized.");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`http://127.0.0.1:${getServicePort()}${pathname}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
      signal: controller.signal,
    });
    const payload = (await response.json()) as T & { error?: string };
    if (!response.ok) throw new Error(payload.error || `Kokoro service returned HTTP ${response.status}`);
    return payload;
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error("Kokoro took too long to respond. Try again with a shorter text.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

async function isServicePortInUse(): Promise<boolean> {
  return new Promise((resolve) => {
    const socket = createConnection({ host: "127.0.0.1", port: getServicePort() });
    const finish = (value: boolean) => {
      socket.removeAllListeners();
      socket.destroy();
      resolve(value);
    };
    socket.setTimeout(500);
    socket.once("connect", () => finish(true));
    socket.once("timeout", () => finish(false));
    socket.once("error", () => finish(false));
  });
}

export async function getRuntimeHealth(): Promise<RuntimeHealth | null> {
  try {
    const result = await request<RuntimeHealth>("/health", undefined, 1_000);
    return result.service === "kokoro-raycast" ? result : null;
  } catch {
    return null;
  }
}

async function startRuntimeInternal(): Promise<RuntimeHealth> {
  const installation = await inspectRuntime();
  if (!installation.ready) throw new Error("Kokoro runtime is not installed. Run “Setup Kokoro” first.");
  await ensureAuthToken();

  const existing = await getRuntimeHealth();
  if (existing?.version === SERVICE_VERSION) return existing;
  if (existing) {
    await request<{ stopped: boolean }>("/shutdown", { method: "POST", body: "{}" }, 3_000).catch(
      () => undefined,
    );
    await new Promise((resolve) => setTimeout(resolve, 600));
  }
  if (await isServicePortInUse()) {
    throw new Error(`Port ${getServicePort()} is already being used by another local application.`);
  }

  // Refresh bundled server utilities whenever the extension is updated.
  await mkdir(installation.runtimeDirectory, { recursive: true });
  await Promise.all([
    copyFile(path.join(environment.assetsPath, "runtime", "kokoro_server.py"), installation.serverScript),
    copyFile(
      path.join(environment.assetsPath, "runtime", "text_utils.py"),
      path.join(installation.runtimeDirectory, "text_utils.py"),
    ),
  ]);

  const preferences = getPreferences();
  const child = spawn(
    installation.pythonExecutable,
    [
      installation.serverScript,
      "--port",
      String(getServicePort()),
      "--data-dir",
      installation.runtimeDirectory,
      "--idle-timeout",
      preferences.idleMinutes,
      "--auth-token-file",
      installation.authTokenFile,
    ],
    {
      detached: true,
      stdio: "ignore",
      windowsHide: true,
    },
  );
  let launchError: Error | null = null;
  child.once("error", (error) => {
    launchError = error;
  });
  child.unref();

  for (let attempt = 0; attempt < 60; attempt += 1) {
    await new Promise((resolve) => setTimeout(resolve, 250));
    const health = await getRuntimeHealth();
    if (health) return health;
    if (launchError) throw launchError;
    if (child.exitCode !== null) {
      throw new Error("The Kokoro service exited during startup. Open Setup Kokoro to inspect the log.");
    }
  }
  throw new Error("The Kokoro service did not start. Open Setup Kokoro to inspect the runtime.");
}

export async function startRuntime(): Promise<RuntimeHealth> {
  if (!runtimeStartPromise) runtimeStartPromise = startRuntimeInternal();
  try {
    return await runtimeStartPromise;
  } finally {
    runtimeStartPromise = null;
  }
}

export async function speakText(text: string, options: SpeakOptions = {}): Promise<SpeakResult> {
  await startRuntime();
  const voice = options.voice ?? (await getActiveVoice());
  const speed = options.speed ?? getDefaultSpeed();
  return request<SpeakResult>("/speak", {
    method: "POST",
    body: JSON.stringify({ text, voice: voice.id, language: voice.language, speed }),
  });
}

export async function stopSpeech(): Promise<boolean> {
  const health = await getRuntimeHealth();
  if (!health) return false;
  const result = await request<{ stopped: boolean }>("/stop", { method: "POST", body: "{}" }, 3_000);
  return result.stopped;
}

export async function pauseSpeech(): Promise<boolean> {
  const health = await getRuntimeHealth();
  if (!health) return false;
  const result = await request<{ paused: boolean }>("/pause", { method: "POST", body: "{}" }, 3_000);
  return result.paused;
}

export async function resumeSpeech(): Promise<boolean> {
  const health = await getRuntimeHealth();
  if (!health) return false;
  const result = await request<{ resumed: boolean }>("/resume", { method: "POST", body: "{}" }, 3_000);
  return result.resumed;
}

export async function restartSpeech(): Promise<boolean> {
  const health = await getRuntimeHealth();
  if (!health) return false;
  const result = await request<{ restarted: boolean }>("/restart", { method: "POST", body: "{}" }, 3_000);
  return result.restarted;
}

export async function seekSpeech(positionSeconds: number): Promise<boolean> {
  const health = await getRuntimeHealth();
  if (!health) return false;
  const result = await request<{ sought: boolean }>(
    "/seek",
    { method: "POST", body: JSON.stringify({ positionSeconds }) },
    3_000,
  );
  return result.sought;
}
