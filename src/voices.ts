import type { Voice } from "./types";

const samples: Record<string, string> = {
  "pt-br": "Olá! Esta é uma demonstração da voz Kokoro em português do Brasil.",
  "en-us": "Hello! This is a natural voice generated locally with Kokoro.",
  "en-gb": "Hello! This is a British voice generated locally with Kokoro.",
  es: "Hola. Esta es una demostración de voz generada localmente con Kokoro.",
  "fr-fr": "Bonjour. Ceci est une démonstration vocale générée localement avec Kokoro.",
  it: "Ciao. Questa è una dimostrazione vocale generata localmente con Kokoro.",
  hi: "नमस्ते। यह कोकोरो द्वारा स्थानीय रूप से उत्पन्न आवाज़ है।",
};

function voice(
  id: string,
  name: string,
  language: string,
  languageLabel: string,
  gender: Voice["gender"],
  description: string,
): Voice {
  return { id, name, language, languageLabel, gender, description, sample: samples[language] };
}

export const voices: Voice[] = [
  voice("pf_dora", "Dora", "pt-br", "Português (Brasil)", "Female", "Clara e equilibrada"),
  voice("pm_alex", "Alex", "pt-br", "Português (Brasil)", "Male", "Natural e versátil"),
  voice("pm_santa", "Santa", "pt-br", "Português (Brasil)", "Male", "Grave e expressiva"),

  voice("af_heart", "Heart", "en-us", "English (US)", "Female", "Highest-rated American voice"),
  voice("af_bella", "Bella", "en-us", "English (US)", "Female", "Warm and expressive"),
  voice("af_nicole", "Nicole", "en-us", "English (US)", "Female", "Calm narration"),
  voice("af_sarah", "Sarah", "en-us", "English (US)", "Female", "Balanced delivery"),
  voice("am_fenrir", "Fenrir", "en-us", "English (US)", "Male", "Confident delivery"),
  voice("am_michael", "Michael", "en-us", "English (US)", "Male", "Balanced delivery"),

  voice("bf_emma", "Emma", "en-gb", "English (UK)", "Female", "Natural British narration"),
  voice("bf_alice", "Alice", "en-gb", "English (UK)", "Female", "Light British delivery"),
  voice("bm_fable", "Fable", "en-gb", "English (UK)", "Male", "Storytelling voice"),
  voice("bm_george", "George", "en-gb", "English (UK)", "Male", "Classic British delivery"),

  voice("ef_dora", "Dora", "es", "Español", "Female", "Voz española clara"),
  voice("em_alex", "Alex", "es", "Español", "Male", "Voz española natural"),
  voice("em_santa", "Santa", "es", "Español", "Male", "Voz española grave"),

  voice("ff_siwis", "Siwis", "fr-fr", "Français", "Female", "Voix française naturelle"),
  voice("if_sara", "Sara", "it", "Italiano", "Female", "Voce italiana chiara"),
  voice("im_nicola", "Nicola", "it", "Italiano", "Male", "Voce italiana naturale"),

  voice("hf_alpha", "Alpha", "hi", "हिन्दी", "Female", "स्पष्ट महिला आवाज़"),
  voice("hf_beta", "Beta", "hi", "हिन्दी", "Female", "सहज महिला आवाज़"),
  voice("hm_omega", "Omega", "hi", "हिन्दी", "Male", "गहरी पुरुष आवाज़"),
  voice("hm_psi", "Psi", "hi", "हिन्दी", "Male", "सहज पुरुष आवाज़"),
];

export const DEFAULT_VOICE_ID = "pf_dora";

export const voiceGroups = Array.from(new Set(voices.map((item) => item.languageLabel))).map((label) => ({
  label,
  voices: voices.filter((item) => item.languageLabel === label),
}));

export function findVoice(id: string | undefined): Voice {
  return voices.find((item) => item.id === id) ?? voices.find((item) => item.id === DEFAULT_VOICE_ID)!;
}
