import { LocalStorage, getPreferenceValues } from "@raycast/api";
import type { Preferences } from "./types";
import { DEFAULT_VOICE_ID, findVoice } from "./voices";

const ACTIVE_VOICE_KEY = "activeVoiceId";

export async function getActiveVoice() {
  const id = await LocalStorage.getItem<string>(ACTIVE_VOICE_KEY);
  return findVoice(id ?? DEFAULT_VOICE_ID);
}

export async function setActiveVoice(id: string) {
  await LocalStorage.setItem(ACTIVE_VOICE_KEY, id);
}

export function getPreferences(): Preferences {
  return getPreferenceValues<Preferences>();
}

export function getDefaultSpeed(): number {
  const value = Number(getPreferences().defaultSpeed);
  return Number.isFinite(value) ? value : 1;
}

export function getMaximumCharacters(): number {
  const value = Number.parseInt(getPreferences().maxCharacters, 10);
  return Number.isFinite(value) ? value : 12_000;
}

export function getServicePort(): number {
  const value = Number.parseInt(getPreferences().servicePort, 10);
  return Number.isInteger(value) && value >= 1024 && value <= 65535 ? value : 17_860;
}
