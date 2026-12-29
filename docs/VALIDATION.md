# Testing the TITUS 0.10.0 release

The [release workflow](../.github/workflows/main.yml) requires both the full test suite and the separate CodeQL run on the same main commit. It also checks the tag, downloads all five archives and the checksum list and verifies GitHub’s Latest designation.

The [initial Linux and QEMU results](../VERIFICATION-0.10.md) were followed by tests on GitHub runners. These are the first successful platform jobs for [the integration commit](https://github.com/ddemangel/TITUS/commit/52c0190a13a67888dbbb1bddce5fa2a1bf1074b1). Check the [main workflow](https://github.com/ddemangel/TITUS/actions/workflows/main.yml) for the current commit.

| Platform | Checks on that system |
| --- | --- |
| [Linux x86-64](https://github.com/ddemangel/TITUS/actions/runs/52329369948/job/161844132182) | Checked native images and C seed, regenerated both Linux compilers byte for byte, replayed 46 programs in the interpreter, direct and C11 builds, tested installation and native behavior. |
| [Linux ARM64](https://github.com/ddemangel/TITUS/actions/runs/52329419575/job/161844301586) | Rebuilt the ARM64 compiler on ARM64, compared its bytes, replayed 46 cases in interpreter and direct modes, and ran the stock demo and catalogue conversion. |
| [Apple Silicon](https://github.com/ddemangel/TITUS/actions/runs/52329419575/job/161844302018) and [Intel Mac](https://github.com/ddemangel/TITUS/actions/runs/52329369948/job/161844132159) | Compared interpreter, demo and generated stock executable to the reference, checked the CLI and converted a catalogue to Python syntax and back. |
| [Windows x64](https://github.com/ddemangel/TITUS/actions/runs/52329419575/job/161844302419) | Checked version, JSON profile and diagnostics, compared the stock demo, interpreter and generated executable to the reference. |

The desktop tests exercise the reduced profile. They do not establish feature parity with Linux, code signing, notarization or deployment readiness. The [compatibility suite](https://github.com/ddemangel/TITUS/tree/v0.7.0/tests) runs independently with 0.7 dependencies. The [benchmark](../benchmarks/) checks output bytes before reporting times. CI does not gate merges on wall-clock timings.

[Historical 0.7 validation](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/VALIDATION.md)
