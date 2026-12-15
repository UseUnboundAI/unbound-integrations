import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { onActivate, onDisable } from './index.js';
test('Unbound offers exactly the chat catalog and leaves the key to SillyTavern', () => {
    const models = JSON.parse(readFileSync(new URL('./models.json', import.meta.url)));
    let count = 0;
    globalThis.SillyTavern = {getContext: () => ({customProviders: {
        apiVersion: 1,
        register(id, options) {
            assert.equal(id, 'unbound');
            assert.equal(options.defaults.custom_url, 'https://api.useunbound.ai/v1');
            assert.deepEqual(options.auth, {mode: 'bearer', required: true});
            assert.deepEqual(options.models.suggestions, models.map(m => ({id:m.id, label:m.name})));
            count++;
            return {unregister(){ count--; }};
        }
    }})};
    onActivate(); onActivate();
    assert.equal(count, 1);
    onDisable(); onDisable();
    assert.equal(count, 0);
    delete globalThis.SillyTavern;
});
