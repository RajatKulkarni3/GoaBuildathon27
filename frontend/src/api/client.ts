import { getPlatform } from "../platform";
import type { components } from "./schema";

export type HealthStatus = components["schemas"]["HealthResponse"];

export async function fetchHealth(): Promise<HealthStatus> {
  const baseUrl = getPlatform().getServerBaseUrl();
  const response = await fetch(`${baseUrl}/health`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Server returned ${response.status}`);
  }
  return (await response.json()) as HealthStatus;
}
