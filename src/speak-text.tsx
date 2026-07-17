import {
  Action,
  ActionPanel,
  Clipboard,
  Form,
  Icon,
  Toast,
  closeMainWindow,
  getSelectedText,
  showToast,
} from "@raycast/api";
import { useEffect, useState } from "react";
import { formatDuration } from "./presentation";
import { userFacingError } from "./errors";
import { getActiveVoice, getDefaultSpeed, getMaximumCharacters } from "./settings";
import { speakText, stopSpeech } from "./runtime";
import type { Voice } from "./types";
import { findVoice, voiceGroups } from "./voices";

const speedOptions = [0.75, 0.9, 1, 1.15, 1.3, 1.5];

export default function Command() {
  const [text, setText] = useState("");
  const [voiceId, setVoiceId] = useState("pf_dora");
  const [speed, setSpeed] = useState(String(getDefaultSpeed()));
  const [isLoading, setIsLoading] = useState(false);
  const [textError, setTextError] = useState<string>();

  useEffect(() => {
    getActiveVoice().then((voice) => setVoiceId(voice.id));
    getSelectedText()
      .then((selection) => setText(selection.trim()))
      .catch(() => undefined);
  }, []);

  async function handleSpeak() {
    const cleanText = text.trim();
    if (!cleanText) {
      setTextError("Enter or paste text to speak.");
      return;
    }
    const maximum = getMaximumCharacters();
    if (cleanText.length > maximum) {
      setTextError(`Keep the text under ${maximum.toLocaleString()} characters.`);
      return;
    }

    setIsLoading(true);
    const voice: Voice = findVoice(voiceId);
    const toast = await showToast({ style: Toast.Style.Animated, title: `Preparing ${voice.name}` });
    try {
      const result = await speakText(cleanText, { voice, speed: Number(speed) });
      toast.style = Toast.Style.Success;
      toast.title = "Playback started";
      toast.message = `${voice.name} · ${formatDuration(result.durationSeconds)}`;
      await closeMainWindow({ clearRootSearch: true });
    } catch (error) {
      toast.style = Toast.Style.Failure;
      toast.title = "Could not generate speech";
      toast.message = userFacingError(error);
    } finally {
      setIsLoading(false);
    }
  }

  async function useClipboard() {
    const clipboard = await Clipboard.readText();
    if (clipboard) {
      setText(clipboard);
      setTextError(undefined);
    } else {
      await showToast({ style: Toast.Style.Failure, title: "Clipboard does not contain text" });
    }
  }

  return (
    <Form
      isLoading={isLoading}
      navigationTitle="Speak Text"
      actions={
        <ActionPanel>
          <Action.SubmitForm title="Speak Text" icon={Icon.SpeakerHigh} onSubmit={handleSpeak} />
          <Action title="Use Clipboard Text" icon={Icon.Clipboard} onAction={useClipboard} />
          <Action
            title="Stop Speaking"
            icon={Icon.Stop}
            onAction={async () => {
              const stopped = await stopSpeech();
              await showToast({
                style: stopped ? Toast.Style.Success : Toast.Style.Failure,
                title: stopped ? "Playback stopped" : "Nothing is playing",
              });
            }}
          />
        </ActionPanel>
      }
    >
      <Form.Description text="Private, local speech generation with Kokoro. The first request after an idle timeout may take a little longer." />
      <Form.TextArea
        id="text"
        title="Text"
        placeholder="Paste text here, or launch Read Selected Text directly from another app."
        value={text}
        error={textError}
        onChange={(value) => {
          setText(value);
          if (textError) setTextError(undefined);
        }}
      />
      <Form.Separator />
      <Form.Dropdown id="voice" title="Voice" value={voiceId} onChange={setVoiceId}>
        {voiceGroups.map((group) => (
          <Form.Dropdown.Section key={group.label} title={group.label}>
            {group.voices.map((voice) => (
              <Form.Dropdown.Item
                key={voice.id}
                value={voice.id}
                title={`${voice.name} — ${voice.description}`}
                icon={voice.gender === "Female" ? Icon.Person : Icon.PersonCircle}
              />
            ))}
          </Form.Dropdown.Section>
        ))}
      </Form.Dropdown>
      <Form.Dropdown id="speed" title="Speed" value={speed} onChange={setSpeed}>
        {speedOptions.map((value) => (
          <Form.Dropdown.Item key={value} value={String(value)} title={`${value}×`} />
        ))}
      </Form.Dropdown>
    </Form>
  );
}
