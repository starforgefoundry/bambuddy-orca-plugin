import type { Environment } from 'vitest/runtime'

/** Node, with the client build of Svelte: the server build has no reactive state. */
export default {
  name: 'client',
  viteEnvironment: 'client',
  setup: () => ({ teardown: () => undefined }),
} satisfies Environment
