# How fast is TITUS 0.10.0?

For independent orders, the biggest gain here came from processing 1,000 messages at a time with four workers. A single order still has to wait for its own signature, verification, encryption and database work.

## Release measurements

The [0.10.0 run](release.tsv) used the compiler identified by `release0100.currentCompiler` in [builds.json](builds.json) on Debian 13 x86-64. The full script checked the output of each trial. The median for 10,000 orders with the same batch program fell from 16.908 s with one worker to 5.456 s with four. The sequential program took 16.657 s. Earlier preview results are preserved below.

The top-level hashes in `builds.json` verify the 0.10.1 compiler and programs. All timings below refer to the earlier builds named in each table.

## Run it yourself

Use Bash 5 or later on Linux x86-64, from the source checkout. The default run uses only the native TITUS package and standard shell utilities. The full run also needs a C compiler and the [Linux development libraries](../selfhost/README.md) to compare the C11 path. Allow a few minutes.

```sh
bash benchmarks/run.sh smoke
bash benchmarks/run.sh
bash benchmarks/run.sh full
```

Every timed run starts a fresh process. The script compares its output to the expected bytes after timing. It also executes each freshly built program outside the build timer. A failed check stops the experiment. No time threshold can make a functional test pass or fail.

## Two runs on Debian 13 x86-64

Times are medians. Each row has the stated number of measured trials per variant. [Original TITUS samples](samples.json) · [Second run with the public script](recheck.tsv)

| Workload | Trials | 0.9-dev | 0.10.0 | 0.10 recheck |
| --- | ---: | ---: | ---: | ---: |
| [Build an order](orders.titus) directly | 9 | 14.455 ms | 11.217 ms | 33.226 ms |
| Build the same source via C11 | 9 | — | 122.676 ms | 107.634 ms |
| [One signed order and an edited message](orders.titus) | 31 | 6.889 ms | 6.555 ms | 6.733 ms |
| [Two inserts and three lookups](lookup.titus) | 31 | 1.994 ms | 1.546 ms | 1.375 ms |
| [50,000 reads of one price](find.titus) | 21 | 17.909 ms | 14.492 ms | 16.809 ms |
| [5,000 inserts and count an ordered selection](read.titus) | 15 | 6.757 ms | 5.909 ms | 5.696 ms |
| [256 cryptographic cycles without SQL](identity.titus) | 9 | 434.389 ms | 469.845 ms | 450.192 ms |
| [10,000 sequential orders](batch.titus) | 3 | 17.191 s | 17.381 s | 18.790 s |
| [Batches with one worker](batched.titus) | 3 | — | 16.748 s | 17.122 s |
| Same batches with four workers | 3 | — | 5.739 s | 5.570 s |

The 28 December 2026 measurements used a shared Linux host with glibc 2.41, GCC 14.2 and system OpenSSL 3.5.10. Code generation has a ready runtime. Each execution time includes process startup and excludes compilation. The direct application uses bundled SQLite. The C11 build uses system libraries. A dash means no recorded measurement.

The original campaign interleaved variants in a seeded randomized order with a monotonic timer. The public Bash script runs variants consecutively, using the shell wall clock. Both exclude one warm-up per short workload and use no warm-up for 10,000 orders. The shared machine, file cache and harness affect short measurements. Direct compilation ranged from 9.475 to 59.597 ms in the recheck. The original 0.9 development binary is identified by its hash in the samples. The script exercises the current build only.

## Reading the numbers

Each order is signed and verified. A modified order must fail verification. The original is encrypted, written to in-memory SQLite, read back and decrypted. The program checks the recovered value. Batches preserve input order and keep the database on the main thread. They delay the first write until a page is ready. This measures throughput on synthetic data without disk durability, payment processing or a live network.

The ratio of one-worker to four-worker median time was **2.92** in the original run and **3.07** in the recheck. The original time for 50,000 indexed reads fell by **19.1%** relative to the 0.9 build. The 256 isolated cryptographic cycles took **8.2% longer** and the sequential order loop took **1.1% longer**. Three trials are insufficient to establish a small difference reliably. These results apply to the programs above and give no assurance about independent workloads, other languages or security.

## Compiler revision

The two earlier timing runs used the [original preview compiler](https://github.com/ddemangel/TITUS/commit/5c068f7647be7e4abc9a8a7aca22441f812b5649). A subsequent correction added unary negation for decimals. All seven direct Linux benchmark programs compiled to byte-identical executables before and after the change. The [build fingerprints](builds.json) distinguish the compiler revisions. CI regenerates and checks the seven outputs. The compilation and interpreter measurements in the original sample file belong to the initial compiler. The release measures compilation again.
