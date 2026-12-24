import { getMessages } from "../i18n";

export function HelpPage() {
  const { help } = getMessages("en").pages;
  return (
    <section>
      <h1 className="text-2xl font-bold mb-2">{help.title}</h1>
      <p style={{ color: "var(--ink-secondary)" }}>{help.placeholder}</p>
    </section>
  );
}
