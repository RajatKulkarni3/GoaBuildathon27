import { getMessages } from "../i18n";

export function HistoryPage() {
  const { history } = getMessages("en").pages;
  return (
    <section>
      <h1 className="text-2xl font-bold mb-2">{history.title}</h1>
      <p style={{ color: "var(--ink-secondary)" }}>{history.placeholder}</p>
    </section>
  );
}
