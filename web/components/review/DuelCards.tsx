import {
  ArrowRightLeft,
  AudioLines,
  Check,
  ChevronRight,
  Clock,
  Pause,
  Play,
  Volume2,
  VolumeX,
} from "lucide-react";
import type { Duel, DuelClient, DuelResult, Side } from "@/lib/review/types";
import { Cover } from "@/components/review/Cover";
import { clock, Wave } from "@/components/review/Wave";
import styles from "@/components/review/arena.module.css";

export const NAMES: Record<Side, string> = { left: "A", right: "B" };

const fill = (share: number) =>
  ({ "--fill": `${100 * Math.min(1, share)}%` }) as React.CSSProperties;

export function SongText({
  duel,
  which,
  side,
}: {
  duel: Duel;
  which: "a" | "b";
  side?: Side;
}) {
  const end = which === "b" && side ? duel.ends?.[side] : undefined;
  const song = end ? (end.song ?? null) : duel.songs[which];
  const name = end ? end.b : duel.pair[which];
  return (
    <span className={styles.songText}>
      <b title={song?.title ?? name}>{song?.title ?? name}</b>
      {song && <span title={song.artist}>{song.artist}</span>}
    </span>
  );
}

/** The next song of this side: its own when the versions go to different songs. */
const nextTrack = (duel: Duel, side: Side) =>
  duel.ends?.[side]?.track ?? duel.tracks.b;

interface CardProps {
  client: DuelClient;
  duel: Duel;
  side: Side;
  active: boolean;
  playing: boolean;
  broken: boolean;
  onToggle: () => void;
}

interface ListenCardProps extends CardProps {
  positionMs: number;
  loop: boolean;
  volume: number;
  onSeek: (ms: number) => void;
  onVolume: (volume: number) => void;
}

/** One version, before the answer. Both cards are the same but for the sound. */
export function ListenCard({
  client,
  duel,
  side,
  active,
  playing,
  broken,
  positionMs,
  loop,
  volume,
  onToggle,
  onSeek,
  onVolume,
}: ListenCardProps) {
  const name = NAMES[side];
  const at = Math.min(positionMs, duel.duration_ms);
  return (
    <section
      className={styles.card}
      data-active={active || undefined}
      aria-label={`Transition ${name}`}
    >
      <span className={styles.badge} aria-hidden="true">
        {name}
      </span>
      <div className={styles.route}>
        <div className={styles.song}>
          <Cover src={client.coverUrl(duel.tracks.a)} />
          <SongText duel={duel} which="a" />
        </div>
        <ChevronRight size={20} aria-hidden="true" />
        <span className={styles.pill}>
          <AudioLines size={18} />
          <span>Transition</span>({name})
        </span>
        <ChevronRight size={20} aria-hidden="true" />
        <div className={styles.song}>
          <Cover src={client.coverUrl(nextTrack(duel, side))} />
          <SongText duel={duel} which="b" side={side} />
        </div>
      </div>
      <Wave
        name={name}
        heights={duel.waves[side]}
        durationMs={duel.duration_ms}
        requiredMs={duel.required_ms}
        positionMs={at}
        loop={loop}
        onSeek={onSeek}
        onToggle={onToggle}
      />
      {broken ? (
        <p className={styles.broken} role="alert">
          The audio can’t be played. Reload the page to try again.
        </p>
      ) : (
        <div className={styles.controls}>
          <button
            type="button"
            className={styles.play}
            aria-label={`${playing ? "Pause" : "Play"} ${name}`}
            onClick={onToggle}
          >
            {playing ? <Pause size={24} /> : <Play size={24} />}
          </button>
          <span className={styles.time}>
            {clock(at)} / {clock(duel.duration_ms)}
          </span>
          {volume ? (
            <Volume2 size={22} aria-hidden="true" />
          ) : (
            <VolumeX size={22} aria-hidden="true" />
          )}
          <input
            type="range"
            className={styles.volume}
            min={0}
            max={1}
            step={0.05}
            value={volume}
            style={fill(volume)}
            aria-label={`Volume of both versions, at ${name}`}
            title="Volume of both versions"
            onChange={(event) => onVolume(Number(event.target.value))}
          />
        </div>
      )}
    </section>
  );
}

const length = (bars: number, seconds: number) =>
  bars === 0
    ? "Changes on one beat"
    : `${bars < 1 ? "Under a bar" : `${bars} ${bars === 1 ? "bar" : "bars"}`} (${seconds} s)`;

/** One version, after the answer: what it did, and how many chose it. */
export function ResultCard({
  client,
  duel,
  side,
  active,
  playing,
  broken,
  result,
  onToggle,
}: CardProps & { result: DuelResult }) {
  const name = NAMES[side];
  const own = result[side];
  const other = result[side === "left" ? "right" : "left"];
  const share = Math.round((100 * own.picks) / result.listeners);
  const lead = Math.sign(own.picks - other.picks);
  return (
    <section
      className={`${styles.card} ${styles.resultCard}`}
      data-active={active || undefined}
      aria-label={`Transition ${name}`}
    >
      <span className={styles.badge} aria-hidden="true">
        {name}
      </span>
      <div className={styles.resultSongs}>
        <div className={styles.songTall}>
          <Cover src={client.coverUrl(duel.tracks.a)} />
          <SongText duel={duel} which="a" />
        </div>
        <button
          type="button"
          className={styles.replay}
          aria-label={`${playing ? "Pause" : "Play"} ${name}`}
          disabled={broken}
          onClick={onToggle}
        >
          {playing ? <Pause size={22} /> : <Play size={22} />}
        </button>
        <div className={styles.songTall}>
          <Cover src={client.coverUrl(nextTrack(duel, side))} />
          <SongText duel={duel} which="b" side={side} />
        </div>
      </div>
      <div className={styles.facts}>
        {(result.listeners > 1 || result.outcome === side) && (
          <div className={styles.score}>
            {result.listeners > 1 && (
              <p
                className={styles.share}
                data-lead={lead > 0 ? "yes" : lead < 0 ? "no" : undefined}
              >
                <b>{share}%</b>
                <span>of votes</span>
              </p>
            )}
            {result.outcome === side && (
              <p className={styles.yours}>
                <Check size={18} aria-hidden="true" />
                <span>Your vote</span>
              </p>
            )}
          </div>
        )}
        <p className={styles.technique}>
          <AudioLines size={24} aria-hidden="true" />
          <span>{own.technique}</span>
        </p>
        {own.bars !== null && own.seconds !== null && (
          <p>
            <Clock size={24} aria-hidden="true" />
            <span>{length(own.bars, own.seconds)}</span>
          </p>
        )}
        {own.leaves_s !== null && own.enters_s !== null && (
          <p className={styles.cutPoints}>
            <ArrowRightLeft size={24} aria-hidden="true" />
            <span>
              Leaves at {clock(own.leaves_s * 1000)}, enters at{" "}
              {clock(own.enters_s * 1000)}
            </span>
          </p>
        )}
      </div>
    </section>
  );
}
