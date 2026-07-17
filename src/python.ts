import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { getPreferences } from "./settings";

const execFileAsync = promisify(execFile);

export interface PythonCommand {
  executable: string;
  prefixArguments: string[];
  version: string;
}

interface Candidate {
  executable: string;
  prefixArguments?: string[];
}

function candidates(): Candidate[] {
  const configured = getPreferences().pythonPath?.trim();
  const result: Candidate[] = [];
  if (configured) result.push({ executable: configured });
  if (process.platform === "win32") {
    result.push(
      { executable: "py", prefixArguments: ["-3.12"] },
      { executable: "py", prefixArguments: ["-V:Astral/CPython3.12"] },
      { executable: "py", prefixArguments: ["-V:Astral/CPython3.11"] },
      { executable: "py", prefixArguments: ["-3.11"] },
      { executable: "py", prefixArguments: ["-3.10"] },
      { executable: "python" },
      { executable: "python3" },
    );
  } else {
    result.push(
      { executable: "/opt/homebrew/bin/python3" },
      { executable: "/usr/local/bin/python3" },
      { executable: "python3" },
    );
  }
  return result;
}

function supported(version: string) {
  const match = version.match(/Python\s+(\d+)\.(\d+)/i);
  if (!match) return false;
  const major = Number(match[1]);
  const minor = Number(match[2]);
  return major === 3 && minor >= 10 && minor < 13;
}

export async function findPython(): Promise<PythonCommand | null> {
  for (const candidate of candidates()) {
    try {
      const prefixArguments = candidate.prefixArguments ?? [];
      const { stdout, stderr } = await execFileAsync(
        candidate.executable,
        [...prefixArguments, "--version"],
        {
          timeout: 4_000,
          windowsHide: true,
        },
      );
      const version = `${stdout} ${stderr}`.trim();
      if (!supported(version)) continue;

      const resolved = await execFileAsync(
        candidate.executable,
        [...prefixArguments, "-c", "import sys; print(sys.executable)"],
        {
          timeout: 4_000,
          windowsHide: true,
        },
      );
      const executable = resolved.stdout.trim();
      if (executable) return { executable, prefixArguments: [], version };
    } catch {
      // Try the next common installation path.
    }
  }
  return null;
}
