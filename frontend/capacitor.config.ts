import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.rajatkulkarni.apkriskanalyser",
  appName: "APK Risk Analyser",
  webDir: "dist",
  server: {
    // USB mode forwards phone localhost:8000 -> computer 127.0.0.1:8000.
    // Cleartext is restricted to localhost and 127.0.0.1 in network_security_config.xml.
    // Leave cleartext: false here so `cap sync` does not write a global base-config allow.
    androidScheme: "http",
    cleartext: false,
  },
  android: {
    allowMixedContent: false,
  },
};

export default config;
