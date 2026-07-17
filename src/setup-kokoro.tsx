import {
  Action,
  ActionPanel,
  Detail,
  Icon,
  Toast,
  environment,
  open,
  openExtensionPreferences,
  showToast,
} from "@raycast/api";
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { useCallback, useEffect, useRef, useState } from "react";
import path from "node:path";
import { escapeCodeBlock } from "./presentation";
import { userFacingError } from "./errors";
import { findPython } from "./python";
import { getActiveVoice } from "./settings";
import { getRuntimeHealth, getRuntimeInstallation, inspectRuntime, speakText, startRuntime } from "./runtime";

type SetupState = "checking" | "missing" | "installing" | "ready" | "error";

export default function Command() {
  const [state, setState] = useState<SetupState>("checking");
  const [logs, setLogs] = useState("");
  const [error, setError] = useState("");
  const [serviceState, setServiceState] = useState("Stopped");
  const installerRef = useRef<ChildProcessWithoutNullStreams | null>(null);
  const installationCancelledRef = useRef(false);
  const runtime = getRuntimeInstallation();

  const refresh = useCallback(async () => {
    setState("checking");
    const installation = await inspectRuntime();
    if (!installation.ready) {
      setState("missing");
      setServiceState("Not installed");
      return;
    }
    const health = await getRuntimeHealth();
    setServiceState(
      health ? (health.modelLoaded ? "Ready · model loaded" : "Ready · model on demand") : "Ready · sleeping",
    );
    setState("ready");
  }, []);

  useEffect(() => {
    refresh();
    return () => {
      installationCancelledRef.current = true;
      if (installerRef.current && !installerRef.current.killed) installerRef.current.kill();
    };
  }, [refresh]);

  async function installRuntime() {
    installationCancelledRef.current = false;
    setState("installing");
    setLogs("Looking for a compatible Python installation…\n");
    setError("");
    const python = await findPython();
    if (!python) {
      setState("error");
      setError(
        "Python 3.10-3.12 was not found. Install Python 3.12, then retry or set its path in extension preferences.",
      );
      return;
    }

    setLogs((current) => `${current}Using ${python.version} (${python.executable})\n`);
    const installer = path.join(environment.assetsPath, "runtime", "install_runtime.py");
    const assetsDirectory = path.join(environment.assetsPath, "runtime");
    const child = spawn(
      python.executable,
      [
        ...python.prefixArguments,
        installer,
        "--target",
        runtime.runtimeDirectory,
        "--assets-dir",
        assetsDirectory,
      ],
      { env: { ...process.env, PYTHONUNBUFFERED: "1" }, windowsHide: true },
    );
    installerRef.current = child;
    child.stdout.on("data", (chunk) => setLogs((current) => `${current}${String(chunk)}`.slice(-12_000)));
    child.stderr.on("data", (chunk) => setLogs((current) => `${current}${String(chunk)}`.slice(-12_000)));
    child.on("error", (installError) => {
      if (installationCancelledRef.current) return;
      setError(installError.message);
      setState("error");
    });
    child.on("close", async (code) => {
      installerRef.current = null;
      if (installationCancelledRef.current) {
        setLogs((current) => `${current}\nInstallation cancelled.\n`);
        setState("missing");
        return;
      }
      if (code !== 0) {
        setError(`Installer exited with status ${code ?? "unknown"}.`);
        setState("error");
        return;
      }
      try {
        await startRuntime();
        await refresh();
        await showToast({ style: Toast.Style.Success, title: "Kokoro is ready" });
      } catch (startError) {
        setError(userFacingError(startError));
        setState("error");
      }
    });
  }

  async function testRuntime() {
    const voice = await getActiveVoice();
    const toast = await showToast({ style: Toast.Style.Animated, title: `Testing ${voice.name}…` });
    try {
      await speakText(voice.sample, { voice, speed: 1 });
      toast.style = Toast.Style.Success;
      toast.title = "Kokoro is speaking";
      await refresh();
    } catch (testError) {
      toast.style = Toast.Style.Failure;
      toast.title = "Runtime test failed";
      toast.message = userFacingError(testError);
    }
  }

  const statusTitle =
    state === "ready"
      ? "Ready"
      : state === "error"
        ? "Setup needs attention"
        : state === "installing"
          ? "Installing local runtime…"
          : state === "missing"
            ? "One-time setup required"
            : "Checking runtime…";

  const markdown = `# Kokoro Voice\n\n## ${statusTitle}\n\n${
    state === "missing"
      ? "Install the optimized Kokoro ONNX runtime and the quantized voice model. Speech stays on this computer."
      : state === "ready"
        ? `- Runtime: ${serviceState}\n- Model: Kokoro-82M INT8 (~88 MB)\n- Network: loopback only\n- Idle policy: unload automatically`
        : state === "installing"
          ? "The isolated Python environment and model are being prepared. You can follow the latest output below."
          : error || ""
  }\n\n${logs ? `## Installer output\n\n\`\`\`text\n${escapeCodeBlock(logs)}\n\`\`\`` : ""}`;

  return (
    <Detail
      isLoading={state === "checking" || state === "installing"}
      markdown={markdown}
      actions={
        <ActionPanel>
          {(state === "missing" || state === "error") && (
            <Action title="Install Kokoro Runtime" icon={Icon.Download} onAction={installRuntime} />
          )}
          {state === "ready" && <Action title="Test Active Voice" icon={Icon.Play} onAction={testRuntime} />}
          <Action title="Check Again" icon={Icon.ArrowClockwise} onAction={refresh} />
          <Action
            title="Open Runtime Folder"
            icon={Icon.Folder}
            onAction={() => open(runtime.runtimeDirectory)}
          />
          <Action title="Open Extension Preferences" icon={Icon.Gear} onAction={openExtensionPreferences} />
          {state === "installing" && (
            <Action
              title="Cancel Installation"
              icon={Icon.XMarkCircle}
              style={Action.Style.Destructive}
              onAction={() => {
                installationCancelledRef.current = true;
                installerRef.current?.kill();
                installerRef.current = null;
                setState("missing");
              }}
            />
          )}
        </ActionPanel>
      }
    />
  );
}
