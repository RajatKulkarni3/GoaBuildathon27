import { en } from "./en";

// Structured so Hindi (hi) and Marathi (mr) catalogues can be added in Stage B.
export type Locale = "en";
export const messages = { en } as const;

export function getMessages(locale: Locale = "en") {
  return messages[locale];
}
