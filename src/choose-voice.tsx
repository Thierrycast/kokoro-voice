import {
  Action,
  ActionPanel,
  Color,
  Icon,
  List,
  Toast,
  openExtensionPreferences,
  showToast,
} from "@raycast/api";
import { useEffect, useState } from "react";
import { formatDuration } from "./presentation";
import { userFacingError } from "./errors";
import { getActiveVoice, setActiveVoice } from "./settings";
import { speakText, stopSpeech } from "./runtime";
import type { Voice } from "./types";
import { DEFAULT_VOICE_ID, voiceGroups } from "./voices";

export default function Command() {
  const [activeVoiceId, setActiveVoiceId] = useState(DEFAULT_VOICE_ID);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    getActiveVoice()
      .then((voice) => setActiveVoiceId(voice.id))
      .finally(() => setIsLoading(false));
  }, []);

  async function selectVoice(voice: Voice) {
    await setActiveVoice(voice.id);
    setActiveVoiceId(voice.id);
    await showToast({
      style: Toast.Style.Success,
      title: `${voice.name} is now the default voice`,
      message: voice.languageLabel,
    });
  }

  async function previewVoice(voice: Voice) {
    const toast = await showToast({ style: Toast.Style.Animated, title: `Preparing ${voice.name}…` });
    try {
      const result = await speakText(voice.sample, { voice, speed: 1 });
      toast.style = Toast.Style.Success;
      toast.title = `Playing ${voice.name}`;
      toast.message = formatDuration(result.durationSeconds);
    } catch (error) {
      toast.style = Toast.Style.Failure;
      toast.title = "Preview failed";
      toast.message = userFacingError(error);
    }
  }

  return (
    <List isLoading={isLoading} searchBarPlaceholder="Search voices or languages…">
      {voiceGroups.map((group) => (
        <List.Section key={group.label} title={group.label} subtitle={`${group.voices.length} voices`}>
          {group.voices.map((voice) => {
            const isActive = voice.id === activeVoiceId;
            return (
              <List.Item
                key={voice.id}
                title={voice.name}
                subtitle={voice.description}
                keywords={[voice.id, voice.languageLabel, voice.gender]}
                icon={{
                  source: voice.gender === "Female" ? Icon.Person : Icon.PersonCircle,
                  tintColor: isActive ? Color.Green : Color.SecondaryText,
                }}
                accessories={[
                  ...(isActive ? [{ tag: { value: "Default", color: Color.Green } }] : []),
                  { text: voice.gender },
                ]}
                actions={
                  <ActionPanel>
                    <Action
                      title="Use as Default Voice"
                      icon={Icon.CheckCircle}
                      onAction={() => selectVoice(voice)}
                    />
                    <Action title="Preview Voice" icon={Icon.Play} onAction={() => previewVoice(voice)} />
                    <Action
                      title="Stop Preview"
                      icon={Icon.Stop}
                      onAction={async () => {
                        await stopSpeech();
                      }}
                    />
                    <Action
                      title="Open Extension Preferences"
                      icon={Icon.Gear}
                      onAction={openExtensionPreferences}
                    />
                  </ActionPanel>
                }
              />
            );
          })}
        </List.Section>
      ))}
    </List>
  );
}
