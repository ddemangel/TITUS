//! Optional native provider for TITUS ephemeral keys. Private keys never cross the ABI.
//! The caller owns input/output buffers. Unsafe operations are limited to that boundary.
use aes_gcm::{
    Aes256Gcm, KeyInit, Nonce,
    aead::{Aead, Payload},
};
use hkdf::Hkdf;
use libsqlite3_sys as _;
use ml_dsa::{
    Generate, Keypair, MlDsa65, Signature, SigningKey, Verifier, VerifyingKey,
    signature::RandomizedSigner,
};
use ml_kem::{
    DecapsulationKey768, EncapsulationKey768, KeyExport, MlKem768,
    kem::{Decapsulate, Encapsulate, Kem},
};
use sha2::Sha256;
use std::{ptr, slice};
use zeroize::Zeroizing;

const LABEL: &[u8] = b"TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM";
const LIMIT: usize = 16 * 1024 * 1024;
const OVERHEAD: usize = 1088 + 12 + 16;
enum Key {
    Author(Box<SigningKey<MlDsa65>>),
    Verify(Box<VerifyingKey<MlDsa65>>),
    Recipient(Box<DecapsulationKey768>),
}

fn cipher(secret: &[u8]) -> Option<Aes256Gcm> {
    let mut key = Zeroizing::new([0u8; 32]);
    Hkdf::<Sha256>::new(None, secret)
        .expand(LABEL, key.as_mut())
        .ok()?;
    Aes256Gcm::new_from_slice(key.as_ref()).ok()
}

// All lengths here are byte counts. The C adapter validates types and capacities
// before entering each function. No raw pointer is retained except the key handle.
#[unsafe(no_mangle)]
unsafe extern "C" fn tc_generate(
    kem: i32,
    out: *mut u8,
    capacity: usize,
    cache: *mut *mut Key,
) -> *mut Key {
    if cache.is_null() || out.is_null() {
        return ptr::null_mut();
    }
    let key = match (kem, capacity) {
        (0, 1952) => {
            let sk = SigningKey::<MlDsa65>::generate();
            let vk = sk.verifying_key();
            let public = vk.encode();
            // The verification handle owns only a public key. It is dropped separately.
            unsafe { *cache = Box::into_raw(Box::new(Key::Verify(Box::new(vk)))) };
            unsafe { ptr::copy_nonoverlapping(public.as_ptr(), out, public.len()) };
            Key::Author(Box::new(sk))
        }
        (1, 1184) => {
            let (sk, pk) = MlKem768::generate_keypair();
            let public = pk.to_bytes();
            unsafe { ptr::copy_nonoverlapping(public.as_ptr(), out, public.len()) };
            Key::Recipient(Box::new(sk))
        }
        _ => return ptr::null_mut(),
    };
    Box::into_raw(Box::new(key))
}

#[unsafe(no_mangle)]
unsafe extern "C" fn tc_free(handle: *mut Key) {
    if !handle.is_null() {
        unsafe { drop(Box::from_raw(handle)) }
    }
}

#[unsafe(no_mangle)]
unsafe extern "C" fn tc_sign(
    handle: *const Key,
    msg: *const u8,
    n: usize,
    out: *mut u8,
    cap: usize,
) -> i32 {
    if n > LIMIT || cap != 3309 || msg.is_null() || out.is_null() {
        return 0;
    }
    let Some(Key::Author(sk)) = (unsafe { handle.as_ref() }) else {
        return 0;
    };
    let message = unsafe { slice::from_raw_parts(msg, n) };
    let Ok(sig) = sk
        .expanded_key()
        .try_sign_with_rng(&mut getrandom::SysRng, message)
    else {
        return 0;
    };
    let raw = sig.encode();
    unsafe { ptr::copy_nonoverlapping(raw.as_ptr(), out, raw.len()) };
    1
}

#[unsafe(no_mangle)]
unsafe extern "C" fn tc_verify(
    cached: *const Key,
    pk: *const [u8; 1952],
    msg: *const u8,
    n: usize,
    sig: *const [u8; 3309],
) -> i32 {
    if n > LIMIT || msg.is_null() || pk.is_null() || sig.is_null() {
        return 0;
    }
    let decoded;
    let public = match unsafe { cached.as_ref() } {
        Some(Key::Verify(key)) => key.as_ref(),
        None => {
            decoded = VerifyingKey::<MlDsa65>::decode(unsafe { &*pk }.into());
            &decoded
        }
        Some(_) => return 0,
    };
    let Ok(signature) = Signature::<MlDsa65>::try_from(unsafe { &*sig }.as_slice()) else {
        return 0;
    };
    i32::from(
        public
            .verify(unsafe { slice::from_raw_parts(msg, n) }, &signature)
            .is_ok(),
    )
}

fn seal(public: &[u8; 1184], msg: &[u8], out: &mut [u8]) -> Option<()> {
    let key = EncapsulationKey768::new(public.into()).ok()?;
    let (kem, secret) = key.encapsulate();
    let secret = Zeroizing::new(secret);
    let mut iv = [0u8; 12];
    getrandom::fill(&mut iv).ok()?;
    let aad = [LABEL, kem.as_slice()].concat();
    let data = cipher(secret.as_slice())?
        .encrypt(Nonce::from_slice(&iv), Payload { msg, aad: &aad })
        .ok()?;
    out[..1088].copy_from_slice(kem.as_slice());
    out[1088..1100].copy_from_slice(&iv);
    out[1100..].copy_from_slice(&data);
    Some(())
}

#[unsafe(no_mangle)]
unsafe extern "C" fn tc_encrypt(
    pk: *const [u8; 1184],
    msg: *const u8,
    n: usize,
    out: *mut u8,
    cap: usize,
) -> i32 {
    if n > LIMIT || cap != n + OVERHEAD || pk.is_null() || msg.is_null() || out.is_null() {
        return 0;
    }
    let (public, message, dest) = unsafe {
        (
            &*pk,
            slice::from_raw_parts(msg, n),
            slice::from_raw_parts_mut(out, cap),
        )
    };
    i32::from(seal(public, message, dest).is_some())
}

fn open(sk: &DecapsulationKey768, packet: &[u8], dest: &mut [u8]) -> Option<()> {
    let (kem, body) = packet.split_at(1088);
    let (iv, sealed) = body.split_at(12);
    let secret = Zeroizing::new(sk.decapsulate(kem.try_into().ok()?));
    let aad = [LABEL, kem].concat();
    let plain = Zeroizing::new(
        cipher(secret.as_slice())?
            .decrypt(
                Nonce::from_slice(iv),
                Payload {
                    msg: sealed,
                    aad: &aad,
                },
            )
            .ok()?,
    );
    dest.copy_from_slice(&plain);
    Some(())
}

#[unsafe(no_mangle)]
unsafe extern "C" fn tc_decrypt(
    handle: *const Key,
    packet: *const u8,
    n: usize,
    out: *mut u8,
    cap: usize,
) -> i32 {
    if cap > LIMIT || n != cap + OVERHEAD || packet.is_null() || out.is_null() {
        return 0;
    }
    let Some(Key::Recipient(sk)) = (unsafe { handle.as_ref() }) else {
        return 0;
    };
    let (input, dest) = unsafe {
        (
            slice::from_raw_parts(packet, n),
            slice::from_raw_parts_mut(out, cap),
        )
    };
    i32::from(open(sk, input, dest).is_some())
}
