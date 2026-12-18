/**
 * Reads a listening pack's data files. From a server it fetches them. Opened from disk
 * (a double click on index.html) a page may not fetch, so it loads the script copy that
 * `rdj learn pack` puts next to each file.
 */
declare global {
  var rdjFiles: Record<string, unknown> | undefined;
}

export const onDisk = () => globalThis.location?.protocol === "file:";

function loadScript(path: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `${path}.js`;
    script.onload = () => {
      script.remove();
      const file = globalThis.rdjFiles?.[path];
      if (file === undefined) reject(new Error(`${path}: nothing in it`));
      else resolve(file);
    };
    script.onerror = () => {
      script.remove();
      reject(new Error(`${path}: not in this folder`));
    };
    document.head.append(script);
  });
}

export async function readPackFile<T>(
  path: string,
  fromDisk = onDisk(),
): Promise<T> {
  if (fromDisk) return (await loadScript(path)) as T;
  const reply = await fetch(path);
  if (!reply.ok) throw new Error(`${path}: ${reply.status}`);
  return (await reply.json()) as T;
}
