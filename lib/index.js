import { resolveConfig } from './config.js';
import { createTools } from './tools.js';

export const name = 'dsh-giants';

// Only depend on `tools`. Do not add attachments / llm / webServer here:
// Cordis waits on every declared key, and a missing one leaves the plugin pending.
export const inject = ['tools'];

/**
 * Plugin entry. Deliberately thin: register five tools, unregister them on
 * dispose. All search logic lives in python/giants (stdlib only).
 */
export function apply(ctx, rawConfig = {}) {
  const cfg = resolveConfig(rawConfig);
  const log = (message) => {
    try {
      ctx.logger?.debug?.(`[dsh-giants] ${message}`);
    } catch {
      // host may not provide a logger
    }
  };

  log(`boot dataDir=${cfg.dataDir} python=${cfg.pythonPath || 'auto'} defaultProfile=${cfg.defaultProfile}`);

  const disposers = [];
  try {
    for (const tool of createTools({ cfg, log })) {
      disposers.push(ctx.tools.register(tool));
      log(`registered tool ${tool.name}`);
    }
  } catch (error) {
    for (const dispose of disposers.reverse()) {
      try {
        dispose?.();
      } catch {
        // cleanup failures must not mask the original error
      }
    }
    throw error;
  }

  ctx.effect?.(() => () => {
    for (const dispose of disposers.reverse()) {
      try {
        dispose?.();
      } catch {
        // unload failures must not block the host
      }
    }
    log('disposed');
  });

  return { cfg };
}

export default { name, inject, apply };
