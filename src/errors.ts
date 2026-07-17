export function userFacingError(error: unknown, fallback = "An unexpected error occurred.") {
  const raw = error instanceof Error ? error.message : typeof error === "string" ? error : fallback;
  const message = raw.replace(/\s+/g, " ").trim();
  if (!message || message === "fetch failed") return "Could not reach the local Kokoro runtime.";
  return message.length > 220 ? `${message.slice(0, 217)}...` : message;
}
