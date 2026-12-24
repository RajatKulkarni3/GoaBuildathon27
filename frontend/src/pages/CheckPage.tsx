import { getMessages } from "../i18n";

export function CheckPage() {
  const { check } = getMessages("en").pages;
  return (
    <section>
      <h1 className="text-2xl font-bold mb-2">{check.title}</h1>
      <p style={{ color: "var(--ink-secondary)" }}>{check.placeholder}</p>
    </section>
  );
}
