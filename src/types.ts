export interface Preferences {
  pythonPath?: string;
  defaultSpeed: string;
  idleMinutes: string;
  maxCharacters: string;
  servicePort: string;
}

export interface Voice {
  id: string;
  name: string;
  language: string;
  languageLabel: string;
  gender: "Female" | "Male";
  description: string;
  sample: string;
}

export interface SpeakOptions {
  voice?: Voice;
  speed?: number;
}

export interface SpeakResult {
  sessionId: string;
  durationSeconds: number;
  voice: string;
  chunks: number;
}

export interface RuntimeHealth {
  service: "kokoro-raycast";
  version: string;
  state: "idle" | "loading" | "generating" | "playing" | "paused" | "error";
  modelLoaded: boolean;
  playerRunning: boolean;
  lastError?: string | null;
  sessionId?: string | null;
  durationSeconds?: number;
  positionSeconds?: number;
  voice?: string | null;
  chunks?: number;
}

export interface RuntimeInstallation {
  ready: boolean;
  runtimeDirectory: string;
  pythonExecutable: string;
  serverScript: string;
  modelFile: string;
  voicesFile: string;
  manifestFile: string;
  authTokenFile: string;
}
