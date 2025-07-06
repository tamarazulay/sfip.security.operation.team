
# Input ciphertexts and challenge
ciphertexts = [
    "32510bf0e9a8b9b5b8005d4bb943fa7e4b8fba11c71acd58c11b4b86d979e5621a9045ff6b818a337fff1802eaa0a900e7179695325a2db4f88171f02edae2131332c09095f5f32d590e06ea0edb6e9e53ee41145c1bfaacbf",
    "275519e8b0a8f8b9eb11154bbd13e77f58caaa58c90d9458d4100cbbec59ad620a9052f67e97d8296ef40003aff7a80fab06de85615826aaf88b70a92bdde810413cde9495f5f52d1a2248ff05d36e804ef505135a1afa",
    "275519e8b0a8f8aaf7185945ba43e1784b8fa219de1a9e5c803605bde845e56a19c05ff37c9c8a2368e51d04e0e7b207b70b87d0754421a9bd846bbe3edaa7005b38c0dc8da5ec2f430248ec40dc3c894cee0e464d01a980b5aca9f4544558a207fcaaafab",
    "32510ba980b5aca9f454666b8b26b5735cd6be0cc55f9e5dc25f1facec44e56808de13f27c94da606ef90c1dfca0ad07ac06de837d4426a9f88b70a92bdde810413cde9485b6bc275f084ff809d020831cfc0e141917e6bca9f8bcea1b515fae17fa",
    "285c18ecbbfbb1a1e8185047a80de13057c0bb0a8a109a46801c19b0fd5daa6c1bd143f2709b8a2176fb0202e6f4a80bb4438b8377113ca5bdc863a02bdbe80156398e9f9eacec37554b4ae202cd2f8255ff12",
    "254b07ebe9bfaaadff135c44aa43fc630ec0a01d8a108b08d4170ee9fa48bc7849c45cba6a97c6367fbc1918e6f3e005af02929c775f2fa8f88a77a47bddef1241388e9d9eb0bc2c4e0343f940c82f894fba150956",
    "27491efba6adbda8b8174753bd17fa775ccebe10c31ccd44c91d19a8ff40a07849d141ff3988cf327cf31f1deeeea303e7178b9e775568abb79a22a433cca73e5d29cb90cc94ee20520252ee03cb3b8259",
    "2a561dfae9b4beecfb1b5b5ebf0cf93041c9ee0cc21acd58d2161da8f94ce5600cc913fb7594c53769bc0c1eafe1b412a600959560113ca2f89870bf3fdce4121328c09d99a1f42c48025cee049f3d995bf400124c1cecbafbb7a2b8165042ac0fefe9b4beecd11a414fa1",
    "27190de6a4b6b7a2b8045c5eab02f97c0ec6bd58df0c8446c75f0ae9ef45aa68029050f36990cf323ae80250eaeea314be138ad0735d24edac8067f02bc8f4044432dc989ff5fa2c484b55ff0fcd2f9759",
    "2f4d4ee0bafbbdbfeb115b5ea402f9305ac7af0c8a108344d95f0ab9fd5baa7d0cd413f96b81da3475fb1f11ffe8a905e700919e61453ab8bb9c71f039cca7125e2dc29395b0f863530506c20ecb2b9c1cea13095d1beabda8",
]
challenge_ct = "315107e5acfbadbff11a520aac43e6645ccaaf158a1c8458c81a19e9e34cb36e1b9056ec7c8a8a3569f94d04e7e5e00da21ade9d7d432dedac8063be7bc6e914567dc78fcca1f4261a1843e812da3a"

# Convert ciphertexts to byte arrays
ciphertexts = [bytes.fromhex(ct) for ct in ciphertexts]
challenge_ct_bytes = bytes.fromhex(challenge_ct)

# XOR two byte arrays
def xor_bytes(b1, b2):
    return bytes([b1[i] ^ b2[i] for i in range(min(len(b1), len(b2)))])

# Common words to search for
common_words = [
    'the ', 'and ', 'to ', 'of ', 'a ', 'in ', 'that ', ' is ', 'was ', 'he ', 'for ', 'it ', 
    'with ', 'as ', 'his ', 'on ', 'be ', 'at ', 'by ', ' this ', ' have ', ' from ', ' or ', ' one ', 
    'had ', 'not ', 'but ', 'what ', 'all ', 'were ', 'we ', 'when ', 'your ', 'can ', 'said ', 
    'there ', 'use ', 'an ', 'each ', 'which ', 'she ', 'do ', 'how ', 'their ', 'if ', 'will ', 
    'up ', 'about ', 'out ', 'then ', 'them ', 'these ', 'so ', 'her ', 'would ', 'make ', 
    'like ', 'him ', 'into ', 'time ', 'has ', 'look ', 'two ', 'more ', 'write ', 'go ', 'see ', 
    'no ', 'way ', 'could ', 'people ', 'my ', 'than ', 'first ', 'been ', 'call ', 'who ', 
    'its ', 'now ', 'find ', 'long ', 'down ', 'day ', 'did ', 'get ', 'come ', 'made ', 
    'may ', 'part ', 'over ', 'new ', 'some ', 'only ', 'such ', 'well ', 'where ', 'why ', 
    'many ', 'must ', 'shall ', 'most ', 'those ', 'just ', 'too ', 'much ', 'any ', 'should ', 
    'before ', 'after ', 'through ', 'never ', 'because ', 'every ', 'again ', 'little ', 
    'might ', 'between ', 'few ', 'while ', 'always ', 'good ', 'better ', 'best ', 'great ', 
    'thought ', 'without ', 'under ', 'very ', 'each ', 'same ', 'different ', 'yes ', 'no ', 'thank ', 
    'please ', 'welcome ', 'sure ', 'okay ', 'hello ', 'hi ', 'hey ', 'bye ', ' ', ' follow ', ' approved ',
    'implement ', 'dragging ', 'cryptographic ', ' than ', ' once ', ' OTP ', ' pitfall ', ' control ',
    ' private ', ' own ', ' cipher ', ' used ', ' guidelines ', ' libraries ', ' cryptography ', 'essential '
]

valid_chars = "OTPISAFEabcdefghijklmnopqrstuvwxyz "

from collections import defaultdict

def xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def deduce_key(ciphertexts, challenge_ct_bytes, common_words):
    key_length = len(challenge_ct_bytes)
    key_candidates = defaultdict(list)  # Dictionary to store key candidates for each position

    for i, ct1 in enumerate(ciphertexts):
        for j, ct2 in enumerate(ciphertexts):
            if i >= j:
                continue
            xor_result = xor_bytes(ct1, ct2)
            for word in common_words:
                for k in range(len(xor_result) - len(word) + 1):
                    fragment = xor_result[k : k + len(word)]  # msg1[word_start:word_end] ^ msg2[word_start:word_end]
                    possible_pt = [fragment[m] ^ ord(word[m]) for m in range(len(word))]

                    if all(32 <= byte < 127 for byte in possible_pt) and all(chr(byte) in valid_chars for byte in possible_pt):
                        for m in range(len(word)):
                            key_candidates[k + m].append(ct1[k + m] ^ possible_pt[m])
                            key_candidates[k + m].append(ct2[k + m] ^ possible_pt[m])

    # Determine the final key based on the most frequent key byte for each position
    final_key = [None] * key_length
    for idx in range(key_length):
        if key_candidates[idx]:
            # Filter key candidates by decrypting all ciphers and checking if the result char is in valid_chars
            valid_key_candidates = []
            for candidate in set(key_candidates[idx]):
                if all(chr(ct[idx] ^ candidate) in valid_chars for ct in ciphertexts):
                    valid_key_candidates.append(candidate)
            if valid_key_candidates:
                final_key[idx] = max(valid_key_candidates, key=key_candidates[idx].count)

    return final_key

# Decrypt the challenge ciphertext using the key
def decrypt_challenge(challenge_ct_bytes, key):
    return "".join(
        chr(challenge_ct_bytes[i] ^ key[i]) if key[i] is not None else "."
        for i in range(len(challenge_ct_bytes))
    )

def decrypt_cipher(ciphertexts, key):
    return ["".join(chr(ct[i] ^ key[i]) if key[i] is not None else "." for i in range(len(key))) for ct in ciphertexts]


# Recover the key and decrypt the challenge ciphertext
key = deduce_key(ciphertexts, challenge_ct_bytes, common_words)
plaintext = decrypt_challenge(challenge_ct_bytes, key)
plaintexts = decrypt_cipher(ciphertexts, key)

# Output results
print("Recovered Key:", key)
print(f"\nDecrypted Challenge:\n{plaintext}")
print("\nDecrypted Ciphertexts:")
for i, pt in enumerate(plaintexts):
    print(f"Ciphertext {i+1}: {pt}")
