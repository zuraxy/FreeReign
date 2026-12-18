/**
 * WEB-4: route commands (queue, reorder, prepare, advance, previous, reset) run one at a time,
 * in the order the listener issued them, so a slow engine (the API-backed one renders a
 * transition before it answers) can't apply them out of order. A failed command rejects only
 * its own caller; the next one still runs.
 */
export interface CommandQueue {
  run<T>(command: () => Promise<T>): Promise<T>;
  busy(): boolean;
}

export function createCommandQueue(): CommandQueue {
  let tail: Promise<unknown> = Promise.resolve();
  let pending = 0;
  return {
    run<T>(command: () => Promise<T>): Promise<T> {
      pending += 1;
      const result = tail.then(command).finally(() => {
        pending -= 1;
      });
      tail = result.catch(() => undefined);
      return result;
    },
    busy: () => pending > 0,
  };
}
