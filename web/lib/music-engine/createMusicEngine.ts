/**
 * Which `MusicEngine` the app runs on. The mock is the default; the real engine (ENG-007) is
 * behind a flag, read at build time:
 *
 *   NEXT_PUBLIC_RDJ_ENGINE=api                       use `rdj serve`
 *   NEXT_PUBLIC_RDJ_API_URL=http://127.0.0.1:8765    where it listens (this is the default)
 */
import { ApiMusicEngine } from "@/lib/music-engine/ApiMusicEngine";
import type { MusicEngine } from "@/lib/music-engine/MusicEngine";
import { MockMusicEngine } from "@/lib/music-engine/MockMusicEngine";

export const DEFAULT_API_URL = "http://127.0.0.1:8765";

export function createMusicEngine(
  env: Record<string, string | undefined> = {
    NEXT_PUBLIC_RDJ_ENGINE: process.env.NEXT_PUBLIC_RDJ_ENGINE,
    NEXT_PUBLIC_RDJ_API_URL: process.env.NEXT_PUBLIC_RDJ_API_URL,
  },
): MusicEngine {
  if (env.NEXT_PUBLIC_RDJ_ENGINE === "api") {
    return new ApiMusicEngine({
      baseUrl: env.NEXT_PUBLIC_RDJ_API_URL || DEFAULT_API_URL,
    });
  }
  return new MockMusicEngine();
}
