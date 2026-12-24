import { getMessages } from "../i18n";

export function ResultPage() {
  const { result } = getMessages("en").pages;
  return (
    <section>
      <h1 className="text-2xl font-bold mb-2">{result.title}</h1>
      <p style={{ color: "var(--ink-secondary)" }}>{result.placeholder}</p>
    </section>
  );
}
