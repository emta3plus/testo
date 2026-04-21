#!/usr/bin/env python3
"""
D17 CryptoJS Decryption - Brute Force Key Discovery
====================================================
Tries to decrypt the REAL CryptoJS encrypted strings found in the D17 APK
using the extracted keys and various passphrase combinations.
"""

import base64
import hashlib
import json

# Real CryptoJS encrypted strings from D17 APK
ENCRYPTED_STRINGS = [
    "U2FsdGVkX1/ZFu2n5Jv6Iwmh44CrvqnFggRlS7meYVaS9Uu05avekNnhF724LYTgk0064an33jw8cEvfxL15lA==",
    "U2FsdGVkX18vxEzAkRPY3YsbPaYorxhzwmwoaKiafojeVhHAgoJfCYIF6wfAXuZJUMP=",
    "U2FsdGVkX18EfqIbcbflDGABp2ouMS6jRLhz4VrPLEQ=",
    "U2FsdGVkX18upKGu63a59hvqvp5b6DV36+nUnW6qb/RjitFwkwchKkQOdZoJlBv8fnvNHT3HUgIdAcR5+uilbw==",
]

# Keys and potential passphrases from the APK
CANDIDATES = [
    # Raw hex key 1
    "16e20b66983afee49a6738fafe68af96",
    # Raw hex key 2
    "191970addfcde4003f452798ea2ded9803f8",
    # The original string from bundle (including trailing chars)
    "16e20b66983afee49a6738fafe68af966f",
    "191970addfcde4003f452798ea2ded9803f85",
    # App-related passphrases found in bundle
    "mobipost",
    "D17",
    "d17",
    "digipost",
    "digipostbank",
    "DigiPostBank",
    "poste",
    "PosteTunisienne",
    "mobipostd17",
    "edinar",
    "e-dinar",
    "smart",
    # Binary key as passphrase
    b'\x16\xe2\x0bf\x98:\xfe\xe4\x9ag8\xfa\xfeh\xaf\x96',
    b'\x19\x19p\xad\xdf\xcd\xe4\x00?E\'\x98\xea-\xed\x98\x03\xf8',
]

def evp_bytes_to_key(password, salt, key_len=16, iv_len=16):
    """
    CryptoJS's EVP_BytesToKey implementation (MD5-based KDF).
    This is how CryptoJS derives the AES key and IV from a passphrase + salt.
    """
    dtot = b''
    d = b''
    while len(dtot) < key_len + iv_len:
        d = hashlib.md5(d + password + salt).digest()
        dtot += d
    return dtot[:key_len], dtot[key_len:key_len+iv_len]

def unpad_pkcs7(data):
    """Remove PKCS7 padding."""
    if not data:
        return None
    pad_len = data[-1]
    if pad_len < 1 or pad_len > 16:
        return None
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        return None
    return data[:-pad_len]

def try_decrypt_aes(ciphertext_b64, passphrase):
    """Try to decrypt a CryptoJS AES encrypted string with a given passphrase."""
    try:
        raw = base64.b64decode(ciphertext_b64)
        if raw[:8] != b"Salted__":
            return None
        
        salt = raw[8:16]
        ct = raw[16:]
        
        if isinstance(passphrase, bytes):
            password = passphrase
        else:
            password = passphrase.encode('utf-8')
        
        # Try AES-128-CBC
        key, iv = evp_bytes_to_key(password, salt, key_len=16, iv_len=16)
        from Crypto.Cipher import AES
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted = cipher.decrypt(ct)
        result = unpad_pkcs7(decrypted)
        if result:
            try:
                text = result.decode('utf-8')
                if text.isprintable() or all(c.isprintable() or c in '\n\r\t' for c in text):
                    return f"AES-128-CBC: {text}"
            except:
                pass
        
        # Try AES-256-CBC
        key256, iv256 = evp_bytes_to_key(password, salt, key_len=32, iv_len=16)
        cipher256 = AES.new(key256, AES.MODE_CBC, iv256)
        decrypted256 = cipher256.decrypt(ct)
        result256 = unpad_pkcs7(decrypted256)
        if result256:
            try:
                text256 = result256.decode('utf-8')
                if text256.isprintable() or all(c.isprintable() or c in '\n\r\t' for c in text256):
                    return f"AES-256-CBC: {text256}"
            except:
                pass
        
        return None
    except Exception as e:
        return None

print("=" * 70)
print("  D17 CryptoJS Decryption - Real Encrypted Strings from APK")
print("=" * 70)

print(f"\nFound {len(ENCRYPTED_STRINGS)} encrypted strings in the D17 bundle")
print(f"Trying {len(CANDIDATES)} passphrase candidates per string\n")

total_found = 0

for idx, enc_str in enumerate(ENCRYPTED_STRINGS, 1):
    print(f"\n{'─' * 70}")
    print(f"Encrypted String #{idx}: {enc_str[:50]}...")
    
    raw = base64.b64decode(enc_str)
    salt = raw[8:16]
    ct = raw[16:]
    print(f"  Salt: {salt.hex()}")
    print(f"  Ciphertext: {len(ct)} bytes")
    print(f"  Trying passphrases...")
    
    found = False
    for candidate in CANDIDATES:
        display_name = candidate if isinstance(candidate, str) else f"<binary {len(candidate)} bytes>"
        result = try_decrypt_aes(enc_str, candidate)
        if result:
            print(f"  ✅ DECRYPTED with passphrase: {display_name[:40]}")
            print(f"     {result}")
            found = True
            total_found += 1
    
    if not found:
        print(f"  ❌ No passphrase matched - key may be elsewhere in the code")

print(f"\n{'=' * 70}")
print(f"  Results: {total_found}/{len(ENCRYPTED_STRINGS)} strings decrypted")
print(f"{'=' * 70}")

# Now search for MORE potential passphrases in the bundle
print(f"\n{'─' * 70}")
print("  Searching bundle for potential CryptoJS passphrases...")
print(f"{'─' * 70}")

with open('/home/z/my-project/download/d17_apk/aab_extracted/assets/index.android.bundle', 'rb') as f:
    bundle_data = f.read()

# Search for patterns like: .encrypt("passphrase") or CryptoJS.AES.encrypt("passphrase"
import re

# Look for CryptoJS.AES.encrypt/decrypt calls with string arguments
patterns = [
    rb'\.encrypt\(["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'\.decrypt\(["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'CryptoJS\.AES\.encrypt\(["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'CryptoJS\.AES\.decrypt\(["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'passphrase["\s:=]+["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'pass[ _]?phrase["\s:=]+["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'secret[ _]?key["\s:=]+["\']([A-Za-z0-9_@.]{4,40})["\']',
    rb'enc[ _]?key["\s:=]+["\']([A-Za-z0-9_@.]{4,40})["\']',
]

found_passphrases = set()
for pattern in patterns:
    matches = re.findall(pattern, bundle_data)
    for m in matches:
        try:
            found_passphrases.add(m.decode('utf-8', errors='ignore'))
        except:
            pass

# Also search around the CryptoJS encrypted strings
for match in re.finditer(rb'U2FsdGVkX1[A-Za-z0-9+/=]+', bundle_data):
    start = max(0, match.start() - 200)
    end = min(len(bundle_data), match.end() + 50)
    context = bundle_data[start:end]
    # Look for quoted strings that could be passphrases
    for m2 in re.findall(rb'["\']([A-Za-z0-9_@.#$!%^&*]{4,50})["\']', context):
        try:
            found_passphrases.add(m2.decode('utf-8', errors='ignore'))
        except:
            pass

if found_passphrases:
    print(f"\n  Found {len(found_passphrases)} potential passphrases in the bundle:")
    for p in sorted(found_passphrases)[:30]:
        print(f"    - {p}")
    
    # Try these additional passphrases
    print(f"\n  Trying newly discovered passphrases...")
    for idx, enc_str in enumerate(ENCRYPTED_STRINGS, 1):
        for passphrase in sorted(found_passphrases):
            result = try_decrypt_aes(enc_str, passphrase)
            if result:
                print(f"  ✅ String #{idx} decrypted with: {passphrase}")
                print(f"     {result}")
                total_found += 1
else:
    print(f"\n  No explicit passphrase strings found near CryptoJS calls.")
    print(f"  The passphrase might be:")
    print(f"  1. Computed dynamically at runtime")
    print(f"  2. Derived from a user input (PIN, password)")
    print(f"  3. Stored in native code (Java/Kotlin, not JS)")
    print(f"  4. Hidden in obfuscated code sections")

print(f"\n{'=' * 70}")
print(f"  Final Results: {total_found} successful decryptions")
print(f"{'=' * 70}")
