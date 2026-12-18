/**
 * The store of a Claude artifact, where a listening pack can keep answers (`window.claude.use`).
 * Each viewer writes only under their own ID. Not every viewer may write: then this is off, and
 * the page asks them to copy their answers.
 */
import type {
  Pack,
  PackNote,
  PackVote,
  SharedAnswers,
} from "@/lib/review/PackReviewClient";

interface Doc {
  set(data: Record<string, unknown>): Promise<void>;
}
interface Db {
  doc(path: string): Doc;
  collection(path: string): {
    get(): Promise<{ docs: { data(): Record<string, unknown> | undefined }[] }>;
  };
}
interface User {
  id(): Promise<string | null>;
  can(what: string): Promise<boolean | null>;
}
interface Host {
  use(name: string): Promise<unknown>;
}

export async function connectShared(pack: Pack): Promise<SharedAnswers | null> {
  const host = (window as { claude?: Host }).claude;
  if (!host) return null;
  const [db, user] = (await Promise.all([
    host.use("db"),
    host.use("user"),
  ])) as [Db | null, User | null];
  const id = await user?.id();
  // `can` is null when the platform says nothing: then the first write decides
  if (!db || !user || !id || (await user.can("data.write")) === false)
    return null;
  const mine = `answers/${id}`;
  let introduced = false;
  const read = async (kind: string) => {
    const found = await db.collection(`${mine}/${kind}`).get();
    return found.docs
      .map((doc) => doc.data())
      .filter((data) => data?.pack === pack.pack);
  };
  const write = async (kind: string, row: PackVote | PackNote) => {
    if (!introduced) {
      await db.doc(mine).set({ pack: pack.pack, listener: pack.listener });
      introduced = true;
    }
    await db
      .doc(`${mine}/${kind}/${row.duel_id}`)
      .set({ ...row, pack: pack.pack });
  };
  return {
    async load() {
      const [votes, notes] = await Promise.all([read("votes"), read("notes")]);
      return {
        votes: votes as unknown as PackVote[],
        notes: notes as unknown as PackNote[],
      };
    },
    save: (vote) => write("votes", vote),
    saveNote: (note) => write("notes", note),
  };
}
