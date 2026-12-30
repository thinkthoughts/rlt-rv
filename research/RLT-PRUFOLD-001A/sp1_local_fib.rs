//! Independent RLT-FRO fixture: genuine local CPU core proof of the pinned guest.
use sp1_sdk::{include_elf, Elf, HashableKey, ProveRequest, Prover, ProverClient, ProvingKey,
              SP1Proof, SP1ProofWithPublicValues, SP1PublicValues, SP1Stdin};
use std::{env, fs, path::Path, process};

const ELF: Elf = include_elf!("fibonacci-program");

fn expected(n: u32) -> [u32; 3] {
    match n {
        20 => [20, 6765, 3027],
        21 => [21, 3027, 1873],
        _ => panic!("unregistered request"),
    }
}

fn encode(v: [u32; 3]) -> Vec<u8> {
    v.into_iter().flat_map(u32::to_le_bytes).collect()
}

fn describe_bytes(bytes: &[u8]) {
    println!("PUBLIC_VALUES_HEX={}", hex::encode(bytes));
}

fn is_core(proof: &SP1ProofWithPublicValues) -> bool {
    matches!(&proof.proof, SP1Proof::Core(p) if !p.is_empty())
}

fn refusal(layer: &str, detail: &str, code: i32) -> ! {
    eprintln!("REFUSED layer={layer} detail={detail}");
    process::exit(code)
}

#[tokio::main]
async fn main() {
    let args: Vec<String> = env::args().collect();
    assert!(args.len() >= 2);
    if args[1] == "elf" {
        assert_eq!(args.len(), 3);
        fs::write(&args[2], &*ELF).expect("write embedded guest ELF");
        return;
    }
    assert_eq!(args.len(), 4, "mode n proof-file");
    let mode = args[1].as_str();
    assert!(matches!(mode, "prove" | "verify" | "alter-public"));
    let n: u32 = args[2].parse().expect("registered request n");
    let expected_bytes = encode(expected(n));
    let path = Path::new(&args[3]);
    // Deliberately use explicit local CpuProver, never from_env or a mock.
    let client = ProverClient::builder().cpu().build().await;
    let pk = client.setup(ELF).await.expect("setup");
    let vkey = pk.verifying_key();
    println!("BACKEND=explicit-local-cpu");
    println!("CIRCUIT_VERSION={}", client.version());
    println!("VKEY_HASH_BN254={}", vkey.hash_bn254());

    if mode == "prove" {
        assert!(!path.exists(), "refuse to overwrite evidence");
        let mut stdin = SP1Stdin::new();
        stdin.write(&n);
        let (values, report) = client.execute(ELF, stdin.clone()).await.expect("guest execution");
        assert_eq!(report.exit_code, 0);
        describe_bytes(values.as_slice());
        assert_eq!(values.as_slice(), expected_bytes.as_slice());
        println!("EXECUTION_MATCH");
        println!("CYCLES={}", report.total_instruction_count());
        let proof = client.prove(&pk, stdin).core().await.expect("genuine core proof");
        assert!(is_core(&proof), "empty or unexpected proof mode");
        assert_eq!(proof.sp1_version, client.version());
        assert!(proof.tee_proof.is_none());
        client.verify(&proof, vkey, None).expect("core verification");
        assert_eq!(proof.public_values.as_slice(), expected_bytes.as_slice());
        println!("CRYPTO_ACCEPT REQUEST_MATCH");
        proof.save(path).expect("save proof");
        fs::write(path.with_extension("public.bin"), proof.public_values.as_slice()).expect("save public values");
        return;
    }

    let mut proof = match SP1ProofWithPublicValues::load(path) {
        Ok(p) => p,
        Err(e) => refusal("parse", &e.to_string(), 2),
    };
    if !is_core(&proof) || proof.sp1_version != client.version() || proof.tee_proof.is_some() {
        refusal("identity", "unexpected proof kind/version/TEE field", 4);
    }
    if mode == "alter-public" {
        assert_eq!(n, 20);
        // This is an in-memory negative control of a locally generated public test artifact only.
        assert_eq!(proof.public_values.as_slice(), expected_bytes.as_slice());
        client.verify(&proof, vkey, None).expect("positive control before alteration");
        let mut changed = SP1PublicValues::new();
        for x in [20u32, 6766, 3027] { changed.write(&x); }
        assert_eq!(changed.as_slice(), encode([20,6766,3027]).as_slice());
        proof.public_values = changed;
        describe_bytes(proof.public_values.as_slice());
        match client.verify(&proof, vkey, None) {
            Err(e) => refusal("cryptographic", &e.to_string(), 4),
            Ok(()) => { eprintln!("UNEXPECTED CRYPTO_ACCEPT altered values"); process::exit(9); }
        }
    }
    describe_bytes(proof.public_values.as_slice());
    if let Err(e) = client.verify(&proof, vkey, None) {
        refusal("cryptographic", &e.to_string(), 4);
    }
    println!("CRYPTO_ACCEPT");
    if proof.public_values.as_slice() != expected_bytes.as_slice() {
        refusal("request", "public values differ from independently registered tuple", 3);
    }
    println!("REQUEST_MATCH");
}
