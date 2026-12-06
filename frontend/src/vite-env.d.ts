/// <reference types="vite/client" />

// Tells TypeScript which VITE_ environment variables exist and their types,
// so import.meta.env.VITE_API_URL is type-checked (and typos are caught).
interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
