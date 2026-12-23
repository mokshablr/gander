"use strict";

/*
 * Office files saved with a password, opened with it: issue #107. SheetJS reads what is inside one
 * but takes none of these passwords itself.
 *
 * An .xlsx, .xlsm or .xlsb with a password is a compound file holding the real one encrypted, as
 * MS-OFFCRYPTO lays it out: "agile" from Excel 2010 on, and "standard" from 2007. An .xls keeps its
 * own shape, and only what is in its records is encrypted, in one of three ways: RC4 with a key from
 * MD5, RC4 with one from SHA-1, and an XOR older than both.
 *
 * The hashes and AES are written out here because the browser's own, crypto.subtle, answers each
 * hash with a promise, and a password is hashed 100,000 times over. Nothing here writes, and the
 * password is not kept.
 *
 * An .xls whose workbook is protected but which wants no password to open is encrypted all the same,
 * under one password Excel has built in, and other programs do it to an .xlsx. It is tried first, so
 * those just open: VW_BUILT_IN_PASSWORD.
 */
var VW_BUILT_IN_PASSWORD = "VelvetSweatshop";

/* More turns of the hash than any Office program sets, so a made-up file can't hold the page for ever */
var VW_MOST_SPINS = 10000000;

/* Past this many, ten times what Office sets, the built-in password isn't tried: it would hold the page before anything is asked */
var VW_SLOW_SPINS = 1000000;

/* ------------------------------------------------------------------------------------
 * Bytes
 * ---------------------------------------------------------------------------------- */

function vwJoin() {
  var size = 0, i;
  for (i = 0; i < arguments.length; i++) size += arguments[i].length;
  var out = new Uint8Array(size);
  for (i = 0, size = 0; i < arguments.length; size += arguments[i].length, i++) out.set(arguments[i], size);
  return out;
}

function vwLe32(n) {
  return new Uint8Array([n & 255, n >>> 8 & 255, n >>> 16 & 255, n >>> 24]);
}

function vwReadLe32(b, at) {
  return (b[at] | b[at + 1] << 8 | b[at + 2] << 16 | b[at + 3] << 24) >>> 0;
}

function vwUtf16(text) {
  var out = new Uint8Array(text.length * 2);
  for (var i = 0; i < text.length; i++) {
    out[2 * i] = text.charCodeAt(i) & 255;
    out[2 * i + 1] = text.charCodeAt(i) >> 8;
  }
  return out;
}

/* [b] cut to [size], or made up to it with [pad] */
function vwFitted(b, size, pad) {
  var out = new Uint8Array(size).fill(pad);
  out.set(b.subarray(0, size));
  return out;
}

function vwSame(a, b) {
  if (a.length !== b.length) return false;
  for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

/* ------------------------------------------------------------------------------------
 * Hashes
 * ---------------------------------------------------------------------------------- */

/* [b] with the 1 bit and the length every one of these hashes ends its message with */
function vwPadded(b, block, big) {
  var size = Math.ceil((b.length + 1 + block / 8) / block) * block;
  var out = new Uint8Array(size), bits = b.length * 8, high = Math.floor(b.length / 0x20000000);
  out.set(b);
  out[b.length] = 0x80;
  for (var i = 0; i < 4; i++) {
    out[big ? size - 1 - i : size - 8 + i] = bits >>> 8 * i;
    out[big ? size - 5 - i : size - 4 + i] = high >>> 8 * i;
  }
  return out;
}

/* The words of [h] as bytes, the high byte first, [size] of them */
function vwBigEndian(h, size) {
  var out = new Uint8Array(size);
  for (var i = 0; i < size; i++) out[i] = h[i >> 2] >>> 24 - 8 * (i & 3);
  return out;
}

function vwMd5(b) {
  var m = vwPadded(b, 64, false), h = [0x67452301, 0xEFCDAB89 | 0, 0x98BADCFE | 0, 0x10325476], w = new Int32Array(16);
  var turns = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  for (var at = 0; at < m.length; at += 64) {
    for (var i = 0; i < 16; i++) w[i] = vwReadLe32(m, at + 4 * i);
    var a = h[0], x = h[1], c = h[2], d = h[3];
    for (i = 0; i < 64; i++) {
      var round = i >> 4, f, g;
      if (round === 0) { f = x & c | ~x & d; g = i; }
      else if (round === 1) { f = d & x | ~d & c; g = 5 * i + 1 & 15; }
      else if (round === 2) { f = x ^ c ^ d; g = 3 * i + 5 & 15; }
      else { f = c ^ (x | ~d); g = 7 * i & 15; }
      f = f + a + (Math.floor(Math.abs(Math.sin(i + 1)) * 0x100000000) | 0) + w[g] | 0;
      a = d; d = c; c = x;
      var turn = turns[round * 4 + (i & 3)];
      x = x + (f << turn | f >>> 32 - turn) | 0;
    }
    h = [h[0] + a | 0, h[1] + x | 0, h[2] + c | 0, h[3] + d | 0];
  }
  return vwJoin(vwLe32(h[0]), vwLe32(h[1]), vwLe32(h[2]), vwLe32(h[3]));
}

function vwSha1(b) {
  var m = vwPadded(b, 64, true), h = [0x67452301, 0xEFCDAB89 | 0, 0x98BADCFE | 0, 0x10325476, 0xC3D2E1F0 | 0];
  var w = new Int32Array(80);
  for (var at = 0; at < m.length; at += 64) {
    var i, t;
    for (i = 0; i < 16; i++) w[i] = m[at + 4 * i] << 24 | m[at + 4 * i + 1] << 16 | m[at + 4 * i + 2] << 8 | m[at + 4 * i + 3];
    for (; i < 80; i++) {
      t = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16];
      w[i] = t << 1 | t >>> 31;
    }
    var a = h[0], x = h[1], c = h[2], d = h[3], e = h[4];
    for (i = 0; i < 80; i++) {
      t = (a << 5 | a >>> 27) + e + w[i] + (i < 20 ? (x & c | ~x & d) + 0x5A827999
        : i < 40 ? (x ^ c ^ d) + 0x6ED9EBA1
        : i < 60 ? (x & c | x & d | c & d) + 0x8F1BBCDC
        : (x ^ c ^ d) + 0xCA62C1D6) | 0;
      e = d; d = c; c = x << 30 | x >>> 2; x = a; a = t;
    }
    h = [h[0] + a | 0, h[1] + x | 0, h[2] + c | 0, h[3] + d | 0, h[4] + e | 0];
  }
  return vwBigEndian(h, 20);
}

/* SHA-512's round constants. The high half of each of the first 64 is SHA-256's. */
var VW_SHA_K = (
  "428a2f98d728ae227137449123ef65cdb5c0fbcfec4d3b2fe9b5dba58189dbbc3956c25bf348b53859f111f1b605d019" +
  "923f82a4af194f9bab1c5ed5da6d8118d807aa98a303024212835b0145706fbe243185be4ee4b28c550c7dc3d5ffb4e2" +
  "72be5d74f27b896f80deb1fe3b1696b19bdc06a725c71235c19bf174cf692694e49b69c19ef14ad2efbe4786384f25e3" +
  "0fc19dc68b8cd5b5240ca1cc77ac9c652de92c6f592b02754a7484aa6ea6e4835cb0a9dcbd41fbd476f988da831153b5" +
  "983e5152ee66dfaba831c66d2db43210b00327c898fb213fbf597fc7beef0ee4c6e00bf33da88fc2d5a79147930aa725" +
  "06ca6351e003826f142929670a0e6e7027b70a8546d22ffc2e1b21385c26c9264d2c6dfc5ac42aed53380d139d95b3df" +
  "650a73548baf63de766a0abb3c77b2a881c2c92e47edaee692722c851482353ba2bfe8a14cf10364a81a664bbc423001" +
  "c24b8b70d0f89791c76c51a30654be30d192e819d6ef5218d69906245565a910f40e35855771202a106aa07032bbd1b8" +
  "19a4c116b8d2d0c81e376c085141ab532748774cdf8eeb9934b0bcb5e19b48a8391c0cb3c5c95a634ed8aa4ae3418acb" +
  "5b9cca4f7763e373682e6ff3d6b2b8a3748f82ee5defb2fc78a5636f43172f6084c87814a1f0ab728cc702081a6439ec" +
  "90befffa23631e28a4506cebde82bde9bef9a3f7b2c67915c67178f2e372532bca273eceea26619cd186b8c721c0c207" +
  "eada7dd6cde0eb1ef57d4f7fee6ed17806f067aa72176fba0a637dc5a2c898a6113f9804bef90dae1b710b35131c471b" +
  "28db77f523047d8432caab7b40c724933c9ebe0a15c9bebc431d67c49c100d4c4cc5d4becb3e42b6597f299cfc657e2a" +
  "5fcb6fab3ad6faec6c44198c4a475817"
).match(/.{8}/g).map(function (word) { return parseInt(word, 16) | 0; });

function vwSha256(b) {
  var m = vwPadded(b, 64, true), w = new Int32Array(64);
  var h = [0x6A09E667, 0xBB67AE85 | 0, 0x3C6EF372, 0xA54FF53A | 0, 0x510E527F, 0x9B05688C | 0, 0x1F83D9AB, 0x5BE0CD19];
  function turn(x, n) { return x >>> n | x << 32 - n; }
  for (var at = 0; at < m.length; at += 64) {
    var i, s = h.slice();
    for (i = 0; i < 16; i++) w[i] = m[at + 4 * i] << 24 | m[at + 4 * i + 1] << 16 | m[at + 4 * i + 2] << 8 | m[at + 4 * i + 3];
    for (; i < 64; i++) {
      var p = w[i - 15], q = w[i - 2];
      w[i] = w[i - 16] + (turn(p, 7) ^ turn(p, 18) ^ p >>> 3) + w[i - 7] + (turn(q, 17) ^ turn(q, 19) ^ q >>> 10);
    }
    for (i = 0; i < 64; i++) {
      var a = s[0], e = s[4];
      var one = s[7] + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & s[5] ^ ~e & s[6]) + VW_SHA_K[2 * i] + w[i] | 0;
      var two = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & s[1] ^ a & s[2] ^ s[1] & s[2]) | 0;
      s = [one + two | 0, a, s[1], s[2], s[3] + one | 0, e, s[5], s[6]];
    }
    for (i = 0; i < 8; i++) h[i] = h[i] + s[i] | 0;
  }
  return vwBigEndian(h, 32);
}

/*
 * SHA-512, and SHA-384, which is the same from another start and cut short. JavaScript's whole
 * numbers stop short of 64 bits, so each is kept as two halves, high then low, and a sum's low
 * halves are added as ordinary numbers for what they carry into the high ones.
 */
function vwSha512From(start, size) {
  var w = new Int32Array(160), CARRY = 0x100000000;
  return function (b) {
    var m = vwPadded(b, 128, true), h = Int32Array.from(start);
    for (var at = 0; at < m.length; at += 128) {
      var i, low;
      for (i = 0; i < 32; i++) w[i] = m[at + 4 * i] << 24 | m[at + 4 * i + 1] << 16 | m[at + 4 * i + 2] << 8 | m[at + 4 * i + 3];
      for (; i < 160; i += 2) {
        var ph = w[i - 30], pl = w[i - 29], qh = w[i - 4], ql = w[i - 3];
        low = ((pl >>> 1 | ph << 31) ^ (pl >>> 8 | ph << 24) ^ (pl >>> 7 | ph << 25)) >>> 0;
        low += ((ql >>> 19 | qh << 13) ^ (qh >>> 29 | ql << 3) ^ (ql >>> 6 | qh << 26)) >>> 0;
        low += (w[i - 13] >>> 0) + (w[i - 31] >>> 0);
        w[i + 1] = low;
        w[i] = ((ph >>> 1 | pl << 31) ^ (ph >>> 8 | pl << 24) ^ ph >>> 7) +
          ((qh >>> 19 | ql << 13) ^ (ql >>> 29 | qh << 3) ^ qh >>> 6) + w[i - 14] + w[i - 32] + Math.floor(low / CARRY);
      }
      var ah = h[0], al = h[1], bh = h[2], bl = h[3], ch = h[4], cl = h[5], dh = h[6], dl = h[7];
      var eh = h[8], el = h[9], fh = h[10], fl = h[11], gh = h[12], gl = h[13], hh = h[14], hl = h[15];
      for (i = 0; i < 160; i += 2) {
        low = (hl >>> 0) + (((el >>> 14 | eh << 18) ^ (el >>> 18 | eh << 14) ^ (eh >>> 9 | el << 23)) >>> 0) +
          ((el & fl ^ ~el & gl) >>> 0) + (VW_SHA_K[i + 1] >>> 0) + (w[i + 1] >>> 0);
        var th = hh + ((eh >>> 14 | el << 18) ^ (eh >>> 18 | el << 14) ^ (el >>> 9 | eh << 23)) +
          (eh & fh ^ ~eh & gh) + VW_SHA_K[i] + w[i] + Math.floor(low / CARRY) | 0, tl = low | 0;
        low = (((al >>> 28 | ah << 4) ^ (ah >>> 2 | al << 30) ^ (ah >>> 7 | al << 25)) >>> 0) +
          ((al & bl ^ al & cl ^ bl & cl) >>> 0);
        var uh = ((ah >>> 28 | al << 4) ^ (al >>> 2 | ah << 30) ^ (al >>> 7 | ah << 25)) +
          (ah & bh ^ ah & ch ^ bh & ch) + Math.floor(low / CARRY) | 0, ul = low | 0;
        hh = gh; hl = gl; gh = fh; gl = fl; fh = eh; fl = el;
        low = (dl >>> 0) + (tl >>> 0);
        el = low | 0; eh = dh + th + Math.floor(low / CARRY) | 0;
        dh = ch; dl = cl; ch = bh; cl = bl; bh = ah; bl = al;
        low = (tl >>> 0) + (ul >>> 0);
        al = low | 0; ah = th + uh + Math.floor(low / CARRY) | 0;
      }
      var end = [ah, al, bh, bl, ch, cl, dh, dl, eh, el, fh, fl, gh, gl, hh, hl];
      for (i = 0; i < 16; i += 2) {
        low = (h[i + 1] >>> 0) + (end[i + 1] >>> 0);
        h[i + 1] = low;
        h[i] += end[i] + Math.floor(low / CARRY);
      }
    }
    return vwBigEndian(h, size);
  };
}

/* By the names an agile file gives them */
var VW_HASHES = {
  MD5: vwMd5,
  SHA1: vwSha1,
  "SHA-1": vwSha1,
  SHA256: vwSha256,
  SHA384: vwSha512From([
    0xCBBB9D5D, 0xC1059ED8, 0x629A292A, 0x367CD507, 0x9159015A, 0x3070DD17, 0x152FECD8, 0xF70E5939,
    0x67332667, 0xFFC00B31, 0x8EB44A87, 0x68581511, 0xDB0C2E0D, 0x64F98FA7, 0x47B5481D, 0xBEFA4FA4
  ], 48),
  SHA512: vwSha512From([
    0x6A09E667, 0xF3BCC908, 0xBB67AE85, 0x84CAA73B, 0x3C6EF372, 0xFE94F82B, 0xA54FF53A, 0x5F1D36F1,
    0x510E527F, 0xADE682D1, 0x9B05688C, 0x2B3E6C1F, 0x1F83D9AB, 0xFB41BD6B, 0x5BE0CD19, 0x137E2179
  ], 64)
};

/* ------------------------------------------------------------------------------------
 * Ciphers
 * ---------------------------------------------------------------------------------- */

/* AES's tables: the S-box, its inverse, and a round of decryption for each byte, the first time one is asked for */
var vwAesTables = null;

function vwAesTable() {
  if (vwAesTables) return vwAesTables;
  var box = new Uint8Array(256), back = new Uint8Array(256), mix = new Int32Array(256);
  function twice(x) { return x << 1 ^ (x & 128 ? 0x11B : 0); }
  for (var p = 1, q = 1, i = 0; i < 255; i++) {
    // p goes through every byte but nought, by threes, and q stays its inverse
    var s = q ^ q << 1 ^ q << 2 ^ q << 3 ^ q << 4;
    box[p] = (s ^ s >> 8) & 255 ^ 0x63;
    p = (p ^ twice(p)) & 255;
    q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 255;
    if (q & 128) q ^= 0x09;
  }
  box[0] = 0x63;
  for (i = 0; i < 256; i++) back[box[i]] = i;
  for (i = 0; i < 256; i++) {
    var two = twice(i), four = twice(two), eight = twice(four);
    mix[i] = (eight ^ four ^ two) << 24 | (eight ^ i) << 16 | (eight ^ four ^ i) << 8 | (eight ^ two ^ i);
  }
  return vwAesTables = { box: box, back: back, mix: mix };
}

/* What decrypts [data] under [key], block chained to block from [iv], or each on its own given none */
function vwAesDecrypter(key) {
  var t = vwAesTable(), box = t.box, back = t.back, mix = t.mix;
  var words = key.length / 4, rounds = words + 6, k = new Int32Array(4 * (rounds + 1)), i, x;
  for (i = 0; i < k.length; i++) {
    if (i < words) {
      k[i] = key[4 * i] << 24 | key[4 * i + 1] << 16 | key[4 * i + 2] << 8 | key[4 * i + 3];
      continue;
    }
    x = k[i - 1];
    if (i % words === 0) x = x << 8 | x >>> 24;
    if (i % words === 0 || words > 6 && i % words === 4) {
      x = box[x >>> 24] << 24 | box[x >>> 16 & 255] << 16 | box[x >>> 8 & 255] << 8 | box[x & 255];
    }
    if (i % words === 0) {
      for (var c = 1, n = i / words; n > 1; n--) c = c << 1 ^ (c & 128 ? 0x11B : 0);
      x ^= c << 24;
    }
    k[i] = k[i - words] ^ x;
  }
  function unmix(v) {
    var a = mix[v >>> 24], b = mix[v >>> 16 & 255], c = mix[v >>> 8 & 255], d = mix[v & 255];
    return a ^ (b >>> 8 | b << 24) ^ (c >>> 16 | c << 16) ^ (d >>> 24 | d << 8);
  }
  for (i = 4; i < 4 * rounds; i++) k[i] = unmix(k[i]);

  return function (data, iv) {
    var out = new Uint8Array(data.length & ~15), s = new Int32Array(4), n = new Int32Array(4), swap;
    for (var at = 0; at < out.length; at += 16) {
      for (var j = 0; j < 4; j++) {
        s[j] = (data[at + 4 * j] << 24 | data[at + 4 * j + 1] << 16 | data[at + 4 * j + 2] << 8 | data[at + 4 * j + 3]) ^
          k[4 * rounds + j];
      }
      for (var r = rounds - 1; r > 0; r--) {
        for (j = 0; j < 4; j++) {
          var a = mix[back[s[j] >>> 24]], b = mix[back[s[j + 3 & 3] >>> 16 & 255]];
          var c = mix[back[s[j + 2 & 3] >>> 8 & 255]], d = mix[back[s[j + 1 & 3] & 255]];
          n[j] = a ^ (b >>> 8 | b << 24) ^ (c >>> 16 | c << 16) ^ (d >>> 24 | d << 8) ^ k[4 * r + j];
        }
        swap = s; s = n; n = swap;
      }
      for (j = 0; j < 4; j++) {
        var v = (back[s[j] >>> 24] << 24 | back[s[j + 3 & 3] >>> 16 & 255] << 16 |
          back[s[j + 2 & 3] >>> 8 & 255] << 8 | back[s[j + 1 & 3] & 255]) ^ k[j];
        for (var o = 0; o < 4; o++) {
          var before = !iv ? 0 : at ? data[at - 16 + 4 * j + o] : iv[4 * j + o];
          out[at + 4 * j + o] = v >>> 24 - 8 * o ^ before;
        }
      }
    }
    return out;
  };
}

/* The bytes RC4 makes of [key], one at each call */
function vwRc4(key) {
  var s = new Uint8Array(256), i, j = 0, t;
  for (i = 0; i < 256; i++) s[i] = i;
  for (i = 0; i < 256; i++) {
    j = j + s[i] + key[i % key.length] & 255;
    t = s[i]; s[i] = s[j]; s[j] = t;
  }
  i = j = 0;
  return function () {
    i = i + 1 & 255;
    j = j + s[i] & 255;
    t = s[i]; s[i] = s[j]; s[j] = t;
    return s[s[i] + s[j] & 255];
  };
}

/* [b] through [stream], a cipher that XORs */
function vwThrough(stream, b) {
  return b.map(function (x) { return x ^ stream(); });
}

/* ------------------------------------------------------------------------------------
 * An .xlsx, .xlsm or .xlsb
 * ---------------------------------------------------------------------------------- */

/* The file inside, whose real size comes before it, since its last block is filled up */
function vwPackageSize(encrypted) {
  return Math.min(encrypted.length - 8, vwReadLe32(encrypted, 0) + vwReadLe32(encrypted, 4) * 0x100000000);
}

/* The password hashed with [salt], and that hashed [spins] times more, each with its number before it */
function vwSpun(hash, salt, password, spins) {
  var h = hash(vwJoin(salt, vwUtf16(password)));
  var turn = new Uint8Array(4 + h.length);
  for (var i = 0; i < spins; i++) {
    turn[0] = i; turn[1] = i >>> 8; turn[2] = i >>> 16; turn[3] = i >>> 24;
    turn.set(h, 4);
    h = hash(turn);
  }
  return h;
}

/* Excel 2007's: AES by blocks on their own, under a key from SHA-1 */
function vwStandardLock(info, encrypted) {
  var header = 12, verifier = header + vwReadLe32(info, 8);
  var algorithm = vwReadLe32(info, header + 8), bits = vwReadLe32(info, header + 16);
  // AES of 128, 192 or 256 bits
  if (algorithm < 0x660E || algorithm > 0x6610 || bits !== 128 + 64 * (algorithm - 0x660E)) return null;
  var salt = info.subarray(verifier + 4, verifier + 20);
  return function (password) {
    var h = vwSha1(vwJoin(vwSpun(vwSha1, salt, password, 50000), vwLe32(0)));
    function half(fill) {
      var b = new Uint8Array(64).fill(fill);
      for (var i = 0; i < h.length; i++) b[i] ^= h[i];
      return vwSha1(b);
    }
    var decrypt = vwAesDecrypter(vwJoin(half(0x36), half(0x5C)).slice(0, bits / 8));
    var proof = decrypt(info.subarray(verifier + 20, verifier + 36));
    if (!vwSame(vwSha1(proof), decrypt(info.subarray(verifier + 40, verifier + 72)).slice(0, 20))) return null;
    return decrypt(encrypted.subarray(8)).slice(0, vwPackageSize(encrypted));
  };
}

/*
 * Excel 2010's on: an XML part names the hash, AES's key size and the number of turns. The password
 * opens a key, and the key the file, in pieces of 4,096 bytes that each start afresh.
 */
function vwAgileLock(info, encrypted) {
  var xml = new DOMParser().parseFromString(new TextDecoder().decode(info.subarray(8)), "application/xml");
  var data = xml.getElementsByTagNameNS("*", "keyData")[0];
  // Beside the password there can be a key for a certificate, which has none of this
  var lock = xml.getElementsByTagNameNS("http://schemas.microsoft.com/office/2006/keyEncryptor/password", "encryptedKey")[0];
  if (!data || !lock) return null;
  function bytes(el, name) {
    return Uint8Array.from(atob(el.getAttribute(name) || ""), function (c) { return c.charCodeAt(0); });
  }
  function reads(el) {
    var bits = Number(el.getAttribute("keyBits"));
    return el.getAttribute("cipherAlgorithm") === "AES" && el.getAttribute("cipherChaining") === "ChainingModeCBC" &&
      Number(el.getAttribute("blockSize")) === 16 && (bits === 128 || bits === 192 || bits === 256) &&
      VW_HASHES.hasOwnProperty(el.getAttribute("hashAlgorithm"));
  }
  var spins = Number(lock.getAttribute("spinCount"));
  if (!reads(data) || !reads(lock) || !(spins >= 0 && spins <= VW_MOST_SPINS)) return null;
  var hash = VW_HASHES[lock.getAttribute("hashAlgorithm")], size = lock.getAttribute("keyBits") / 8;
  var salt = bytes(lock, "saltValue"), iv = vwFitted(salt, 16, 0x36);
  var dataHash = VW_HASHES[data.getAttribute("hashAlgorithm")], dataSalt = bytes(data, "saltValue");
  function open(password) {
    var h = vwSpun(hash, salt, password, spins);
    // Each of the three is under a key of its own, made with eight bytes the format gives it
    function part(name, purpose) {
      return vwAesDecrypter(vwFitted(hash(vwJoin(h, new Uint8Array(purpose))), size, 0x36))(bytes(lock, name), iv);
    }
    var proof = hash(part("encryptedVerifierHashInput", [0xFE, 0xA7, 0xD2, 0x76, 0x3B, 0x4B, 0x9E, 0x79]).slice(0, salt.length));
    var kept = part("encryptedVerifierHashValue", [0xD7, 0xAA, 0x0F, 0x6D, 0x30, 0x61, 0x34, 0x4E]);
    if (!vwSame(proof, kept.slice(0, proof.length))) return null;
    var key = part("encryptedKeyValue", [0x14, 0x6E, 0x0B, 0xE7, 0xAB, 0xAC, 0xD0, 0xD6]);
    var decrypt = vwAesDecrypter(key.slice(0, data.getAttribute("keyBits") / 8));
    var out = new Uint8Array(encrypted.length - 8);
    for (var at = 0, piece = 0; at < out.length; at += 4096, piece++) {
      var start = vwFitted(dataHash(vwJoin(dataSalt, vwLe32(piece))), 16, 0x36);
      out.set(decrypt(encrypted.subarray(8 + at, 8 + at + 4096), start), at);
    }
    return out.subarray(0, vwPackageSize(encrypted));
  }
  open.slow = spins > VW_SLOW_SPINS;
  return open;
}

/* ------------------------------------------------------------------------------------
 * An .xls
 * ---------------------------------------------------------------------------------- */

/* A record saying the ones after it are encrypted, and what it becomes once they
   aren't: INTERFACEEND, which says nothing and nothing reads */
var VW_FILEPASS = 0x2F, VW_NO_RECORD = 0xE2;

/* The records that are never encrypted: BOF, FILEPASS, INTERFACEHDR, and four a shared workbook has */
var VW_CLEAR_RECORDS = { 0x0809: 1, 0x2F: 1, 0xE1: 1, 0x0138: 1, 0x0194: 1, 0x0195: 1, 0x0196: 1 };

/* A sheet's record, whose first four bytes, where the sheet starts, are not encrypted either */
var VW_BOUNDSHEET = 0x85;

/* Calls [each] with the type, the start and the size of each record in [b], until it answers true */
function vwRecords(b, each) {
  for (var at = 0; at + 4 <= b.length;) {
    var size = b[at + 2] | b[at + 3] << 8;
    if (each(b[at] | b[at + 1] << 8, at + 4, Math.min(size, b.length - at - 4))) return;
    at += 4 + size;
  }
}

/* [b] with every encrypted byte put through [plain], which takes a byte, its place and its record's size */
function vwRecordsThrough(b, plain) {
  var out = b.slice();
  vwRecords(b, function (type, start, size) {
    if (type === VW_FILEPASS) {
      out[start - 4] = VW_NO_RECORD & 255;
      out[start - 3] = VW_NO_RECORD >> 8;
    }
    if (VW_CLEAR_RECORDS[type]) return;
    for (var at = start + (type === VW_BOUNDSHEET ? 4 : 0); at < start + size; at++) out[at] = plain(b[at], at, size);
  });
  return out;
}

/* RC4 starts again with a new key every 1,024 bytes of the stream, and runs on under those in the clear */
function vwRc4Records(b, keyFor) {
  var stream = null, block = -1, reached = 0;
  return vwRecordsThrough(b, function (x, at) {
    if (at >> 10 !== block) {
      block = at >> 10;
      reached = block << 10;
      stream = vwRc4(keyFor(block));
    }
    for (; reached < at; reached++) stream();
    reached++;
    return x ^ stream();
  });
}

function vwRc4Lock(b, pass) {
  var major = pass[2] | pass[3] << 8, minor = pass[4] | pass[5] << 8;
  var salt, proof, proofHash, hash, keys;
  if (major === 1 && minor === 1) {
    // 40 bits of MD5, as Excel 97 had to
    salt = pass.subarray(6, 22);
    proof = pass.subarray(22, 38);
    proofHash = pass.subarray(38, 54);
    hash = vwMd5;
    keys = function (password) {
      var salted = vwJoin(vwMd5(vwUtf16(password)).subarray(0, 5), salt), all = new Uint8Array(0);
      for (var i = 0; i < 16; i++) all = vwJoin(all, salted);
      var h = vwMd5(all).subarray(0, 5);
      return function (block) { return vwMd5(vwJoin(h, vwLe32(block))); };
    };
  } else if (major >= 2 && major <= 4 && minor === 2) {
    // Windows' own RC4, under 40 to 128 bits of SHA-1
    var header = 14, verifier = header + vwReadLe32(pass, 10), bits = vwReadLe32(pass, header + 16) || 40;
    if (vwReadLe32(pass, header + 8) !== 0x6801 || bits > 128) return null;
    salt = pass.subarray(verifier + 4, verifier + 20);
    proof = pass.subarray(verifier + 20, verifier + 36);
    proofHash = pass.subarray(verifier + 40, verifier + 60);
    hash = vwSha1;
    keys = function (password) {
      var h = vwSha1(vwJoin(salt, vwUtf16(password)));
      return function (block) {
        var key = vwSha1(vwJoin(h, vwLe32(block))).slice(0, bits / 8);
        return bits === 40 ? vwFitted(key, 16, 0) : key;
      };
    };
  } else return null;
  return function (password) {
    var keyFor = keys(password), stream = vwRc4(keyFor(0));
    var said = vwThrough(stream, proof);
    if (!vwSame(hash(said), vwThrough(stream, proofHash))) return null;
    return vwRc4Records(b, keyFor);
  };
}

/* What the XOR makes its key from, as the format gives them */
var VW_XOR_START = [0xE1F0, 0x1D0F, 0xCC9C, 0x84C0, 0x110C, 0x0E10, 0xF1CE, 0x313E, 0x1872, 0xE139, 0xD40F, 0x84F9, 0x280C, 0xA96A, 0x4EC3];
var VW_XOR_BITS = [
  0xAEFC, 0x4DD9, 0x9BB2, 0x2745, 0x4E8A, 0x9D14, 0x2A09, 0x7B61, 0xF6C2, 0xFDA5, 0xEB6B, 0xC6F7, 0x9DCF, 0x2BBF,
  0x4563, 0x8AC6, 0x05AD, 0x0B5A, 0x16B4, 0x2D68, 0x5AD0, 0x0375, 0x06EA, 0x0DD4, 0x1BA8, 0x3750, 0x6EA0, 0xDD40,
  0xD849, 0xA0B3, 0x5147, 0xA28E, 0x553D, 0xAA7A, 0x44D5, 0x6F45, 0xDE8A, 0xAD35, 0x4A4B, 0x9496, 0x390D, 0x721A,
  0xEB23, 0xC667, 0x9CEF, 0x29FF, 0x53FE, 0xA7FC, 0x5FD9, 0x47D3, 0x8FA6, 0x0F6D, 0x1EDA, 0x3DB4, 0x7B68, 0xF6D0,
  0xB861, 0x60E3, 0xC1C6, 0x93AD, 0x377B, 0x6EF6, 0xDDEC, 0x45A0, 0x8B40, 0x06A1, 0x0D42, 0x1A84, 0x3508, 0x6A10,
  0xAA51, 0x4483, 0x8906, 0x022D, 0x045A, 0x08B4, 0x1168, 0x76B4, 0xED68, 0xCAF1, 0x85C3, 0x1BA7, 0x374E, 0x6E9C,
  0x3730, 0x6E60, 0xDCC0, 0xA9A1, 0x4363, 0x86C6, 0x1DAD, 0x3331, 0x6662, 0xCCC4, 0x89A9, 0x0373, 0x06E6, 0x0DCC,
  0x1021, 0x2042, 0x4084, 0x8108, 0x1231, 0x2462, 0x48C4
];
var VW_XOR_PAD = [0xBB, 0xFF, 0xFF, 0xBA, 0xFF, 0xFF, 0xB9, 0x80, 0x00, 0xBE, 0x0F, 0x00, 0xBF, 0x0F, 0x00];

function vwXorLock(b, pass) {
  var wanted = pass[4] | pass[5] << 8;
  return function (password) {
    var letters = [];
    for (var i = 0; i < password.length; i++) letters.push(password.charCodeAt(i) & 255 || password.charCodeAt(i) >> 8);
    var n = letters.length;
    if (!n || n > 15) return null;
    var proof = 0;
    [n].concat(letters).reverse().forEach(function (letter) {
      proof = (proof >> 14 & 1 | proof << 1 & 0x7FFF) ^ letter;
    });
    if ((proof ^ 0xCE4B) !== wanted) return null;
    var key = VW_XOR_START[n - 1], bit = VW_XOR_BITS.length - 1;
    for (i = n - 1; i >= 0; i--) {
      for (var k = 6; k >= 0; k--, bit--) if (letters[i] >> k & 1) key ^= VW_XOR_BITS[bit];
    }
    // The password and then the padding, sixteen bytes in all, each with the half of the key its place takes
    var mask = letters.concat(VW_XOR_PAD).slice(0, 16).map(function (x, at) {
      x ^= at & 1 ? key >> 8 : key & 255;
      return (x >> 1 | x << 7) & 255;
    });
    return vwRecordsThrough(b, function (x, at, size) {
      // A record's own size moves its place along the mask
      x ^= mask[at + size & 15];
      return (x >> 5 | x << 3) & 255;
    });
  };
}

/* ------------------------------------------------------------------------------------
 * Either
 * ---------------------------------------------------------------------------------- */

/*
 * How [bytes], a file, is locked: null if it isn't, or else what opens it, which takes a password
 * and gives the file with none, or null for a wrong one, and is marked slow where one try takes
 * long enough that only a password the reader typed is worth it. [bytes] encrypted in a way not read here
 * throws, with vwPlain on the error, whose message is written for the reader.
 */
function vwOfficeLock(bytes) {
  if (vwReadLe32(bytes, 0) !== 0xE011CFD0) return null;
  var file = XLSX.CFB.read(bytes, { type: "array" });
  function stream(name) {
    var found = XLSX.CFB.find(file, name);
    return found && found.content ? new Uint8Array(found.content) : null;
  }
  var lock = null, encrypted = stream("/EncryptedPackage"), info = stream("/EncryptionInfo");
  if (encrypted && info) {
    var minor = info[2] | info[3] << 8;
    lock = minor === 4 ? vwAgileLock(info, encrypted) : minor === 2 ? vwStandardLock(info, encrypted) : null;
  } else {
    var name = stream("/Workbook") ? "/Workbook" : "/Book", b = stream(name), pass = null;
    if (!b) return null;
    vwRecords(b, function (type, start, size) {
      if (type === VW_FILEPASS) pass = b.slice(start, start + size);
      // It comes in the workbook's own records, which end with this one
      return pass || type === 0x0A;
    });
    if (!pass) return null;
    // Excel 95's is shorter, with no type before its key, and isn't read
    var records = pass.length < 6 ? null : pass[0] | pass[1] << 8 ? vwRc4Lock(b, pass) : vwXorLock(b, pass);
    lock = records && function (password) {
      var plain = records(password);
      if (!plain) return null;
      XLSX.CFB.find(file, name).content = plain;
      // The file's properties, encrypted on their own, which would have SheetJS refuse the whole
      if (XLSX.CFB.find(file, "/encryption")) XLSX.CFB.utils.cfb_del(file, "/encryption");
      return new Uint8Array(XLSX.CFB.write(file, { type: "array" }));
    };
  }
  if (!lock) {
    var error = new Error("It is encrypted, but not in a way Gander can read, so its password would not help.");
    error.vwPlain = true;
    throw error;
  }
  return lock;
}
