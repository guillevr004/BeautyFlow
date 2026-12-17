import { loadEnv } from "vite";
import tailwind from "@tailwindcss/vite";
export default ({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  if (
    command === "build" &&
    (process.env.NETLIFY || env.VITE_API_URL) &&
    !/^https:\/\/[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+\/?$/.test(
      env.VITE_API_URL || "",
    )
  ) {
    throw Error(
      "Configura VITE_API_URL con el origen HTTPS de Render sin /api.",
    );
  }
  return {
    plugins: [tailwind()],
    server: {
      host: "127.0.0.1",
      port: 5173,
      strictPort: true,
      proxy: { "/api": "http://127.0.0.1:8001" },
    },
  };
};
