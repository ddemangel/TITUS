// The exporter copies the flat lib.rs into src/ in each standalone project.
// Cargo also needs a library target when checking the template in place.
#[path = "../lib.rs"]
mod port;
pub use port::*;
