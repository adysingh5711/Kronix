import {
  KRONIX_PLUGIN_VERSION,
  type KronixPluginContext
} from '../types/Plugins';

/**
 * Check that the plugin version matches the expected version.
 * This is a helper function which only generates a warning if there is a mismatch.
 */
export function checkPluginVersion(context: KronixPluginContext) {
  const systemVersion: string = context?.version?.kronix || '';

  if (KRONIX_PLUGIN_VERSION != systemVersion) {
    console.info(
      `Plugin version mismatch! Expected version ${KRONIX_PLUGIN_VERSION}, got ${systemVersion}`
    );
  }
}

/**
 * Helper function to initialize the plugin context.
 */
export function initPlugin(context: KronixPluginContext) {
  // Check that the plugin version matches the expected version
  checkPluginVersion(context);

  // Activate the i18n context for the current locale
  context.i18n?.activate?.(context.locale);
}
