import { showHUD } from "@raycast/api";
import { stopSpeech } from "./runtime";
import { userFacingError } from "./errors";

export default async function Command() {
  try {
    const stopped = await stopSpeech();
    await showHUD(stopped ? "■ Kokoro stopped" : "Kokoro is not speaking");
  } catch (error) {
    await showHUD(`Could not stop Kokoro: ${userFacingError(error)}`);
  }
}
