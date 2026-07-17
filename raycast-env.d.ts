/// <reference types="@raycast/api">

/* 🚧 🚧 🚧
 * This file is auto-generated from the extension's manifest.
 * Do not modify manually. Instead, update the `package.json` file.
 * 🚧 🚧 🚧 */

/* eslint-disable @typescript-eslint/ban-types */

type ExtensionPreferences = {
  /** Python Executable - Optional Python 3.10–3.12 executable used only to install the isolated runtime. Leave empty for automatic detection. */
  "pythonPath"?: string,
  /** Default Speed - Default speech speed for Read Selected Text. */
  "defaultSpeed": "0.75" | "0.9" | "1.0" | "1.15" | "1.3" | "1.5",
  /** Runtime Idle Timeout - Unload the local model after this period without requests to release memory. */
  "idleMinutes": "5" | "15" | "30" | "60" | "0",
  /** Maximum Selection Length - Protects the runtime from accidentally reading an unexpectedly large selection. */
  "maxCharacters": "5000" | "12000" | "25000",
  /** Local Service Port - Port used by the loopback-only Kokoro service. Change only if the default conflicts with another application. */
  "servicePort": string
}
/** Preferences accessible in all the extension's commands */
declare type Preferences = ExtensionPreferences

declare namespace Preferences {
  /** Preferences accessible in the `read-selected-text` command */
  export type ReadSelectedText = ExtensionPreferences & {}
  /** Preferences accessible in the `speak-text` command */
  export type SpeakText = ExtensionPreferences & {}
  /** Preferences accessible in the `choose-voice` command */
  export type ChooseVoice = ExtensionPreferences & {}
  /** Preferences accessible in the `stop-speaking` command */
  export type StopSpeaking = ExtensionPreferences & {}
  /** Preferences accessible in the `setup-kokoro` command */
  export type SetupKokoro = ExtensionPreferences & {}
}

declare namespace Arguments {
  /** Arguments passed to the `read-selected-text` command */
  export type ReadSelectedText = {}
  /** Arguments passed to the `speak-text` command */
  export type SpeakText = {}
  /** Arguments passed to the `choose-voice` command */
  export type ChooseVoice = {}
  /** Arguments passed to the `stop-speaking` command */
  export type StopSpeaking = {}
  /** Arguments passed to the `setup-kokoro` command */
  export type SetupKokoro = {}
}
