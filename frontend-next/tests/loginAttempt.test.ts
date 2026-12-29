// Run with `pnpm test`.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import {
    deleteVerifierForAttempt,
    getVerifierForAttempt,
    savePkceAttempt,
    splitLoginState,
    withAttempt,
} from '../../frontend/src/utils/loginAttempt.ts';

// the data are own enumerable properties, like in a browser (`Object.keys(localStorage)`); the methods are not
function installStorage() {
    const store: Record<string, string> = {};
    for (const [name, fn] of Object.entries({
        getItem: (k: string) => (k in store ? store[k] : null),
        setItem: (k: string, v: string) => void (store[k] = String(v)),
        removeItem: (k: string) => void delete store[k],
    })) {
        Object.defineProperty(store, name, { value: fn, enumerable: false });
    }
    (globalThis as any).localStorage = store;
    return store;
}

beforeEach(() => void installStorage());

test('state: the id is split off, the routing state stays as it was', () => {
    assert.deepEqual(splitLoginState('admin~abc_12'), { state: 'admin', attempt: 'abc_12' });
    assert.deepEqual(splitLoginState('account~x'), { state: 'account', attempt: 'x' });
    assert.deepEqual(splitLoginState('device?code=ABCD~x'), { state: 'device?code=ABCD', attempt: 'x' });
    assert.deepEqual(splitLoginState('admin'), { state: 'admin', attempt: '' });
    assert.deepEqual(splitLoginState(null), { state: '', attempt: '' });
    assert.equal(withAttempt('admin', 'x'), 'admin~x');
});

test('two logins in flight keep their own verifier (the invalid_grant case)', () => {
    const first = savePkceAttempt('verifier-of-the-first-login');
    const second = savePkceAttempt('verifier-of-the-second-login');
    assert.notEqual(first, second);
    // the first login page is used after the second one was started
    assert.equal(getVerifierForAttempt(first), 'verifier-of-the-first-login');
    assert.equal(getVerifierForAttempt(second), 'verifier-of-the-second-login');
});

test('finishing one login leaves the other one alone', () => {
    const a = savePkceAttempt('a');
    const b = savePkceAttempt('b');
    deleteVerifierForAttempt(a);
    assert.equal(getVerifierForAttempt(b), 'b');
    // the id of a login that is gone falls back to the old slot
    assert.equal(getVerifierForAttempt(a), 'b');
});

test('a callback without an id still uses the old slot', () => {
    const store = installStorage();
    store['pkce_verifier'] = 'old-flow';
    assert.equal(getVerifierForAttempt(''), 'old-flow');
    deleteVerifierForAttempt('');
    assert.equal(getVerifierForAttempt(''), '');
});

test('verifiers of attempts older than an hour are dropped on the next login', () => {
    const store = installStorage();
    store['pkce_verifier:old'] = JSON.stringify({ v: 'stale', t: Date.now() - 2 * 60 * 60 * 1000 });
    store['pkce_verifier:broken'] = 'not json';
    const id = savePkceAttempt('fresh');
    assert.equal('pkce_verifier:old' in store, false);
    assert.equal('pkce_verifier:broken' in store, false);
    assert.equal(getVerifierForAttempt(id), 'fresh');
});

test('the generated id never contains the separator', () => {
    for (let i = 0; i < 200; i++) assert.equal(savePkceAttempt('v').includes('~'), false);
});
