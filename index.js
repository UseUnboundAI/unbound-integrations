import suggestions from './suggestions.js';

let registration;

export function onActivate() {
    if (registration) return;
    const { customProviders } = SillyTavern.getContext();
    if (customProviders?.apiVersion !== 1) return;
    registration = customProviders.register('unbound', {
        label: 'Unbound AI',
        defaults: { custom_url: 'https://api.useunbound.ai/v1' },
        models: { mode: 'manual', suggestions },
        auth: { mode: 'bearer', required: true },
        documentationUrl: 'https://useunbound.ai/docs/models',
        supportUrl: 'https://useunbound.ai/settings/api/keys',
        note: 'Create a key in Unbound AI under Settings → API keys, then select a chat model.',
    });
}

export function onDisable() {
    registration?.unregister();
    registration = undefined;
}
