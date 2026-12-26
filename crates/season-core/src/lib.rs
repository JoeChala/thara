//! Mode profiles and the rules for switching between them.
//!
//! This crate decides what a switch should do. It never touches the desktop:
//! adapters outside this crate do that, so every rule here runs in a plain test.
