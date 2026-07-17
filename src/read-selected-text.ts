import { LaunchType, getSelectedText, launchCommand, showHUD } from "@raycast/api";
import { getActiveVoice, getMaximumCharacters } from "./settings";
import { inspectRuntime, speakText } from "./runtime";
import { userFacingError } from "./errors";

export default async function Command() {
  let selectedText = "";
  try {
    selectedText = (await getSelectedText()).trim();
  } catch {
    // Raycast throws when the frontmost application has no readable selection.
  }

  if (!selectedText) {
    await showHUD("Select some text first — opening the text reader");
    await launchCommand({ name: "speak-text", type: LaunchType.UserInitiated });
    return;
  }

  const maximum = getMaximumCharacters();
  if (selectedText.length > maximum) {
    await showHUD(
      `Selection is too long (${selectedText.length.toLocaleString()} / ${maximum.toLocaleString()})`,
    );
    return;
  }

  const voice = await getActiveVoice();
  const runtime = await inspectRuntime();
  if (!runtime.ready) {
    await showHUD("Kokoro needs a one-time setup");
    await launchCommand({ name: "setup-kokoro", type: LaunchType.UserInitiated });
    return;
  }

  try {
    await speakText(selectedText, { voice });
  } catch (error) {
    await showHUD(`Kokoro failed: ${userFacingError(error)}`);
  }
}
