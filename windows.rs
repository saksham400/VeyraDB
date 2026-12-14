// Keep the graphical launcher separate so the shell retains its console.
#![windows_subsystem = "windows"]
use std::{env, io, process::Command};
fn main() -> io::Result<()> {
    let app = env::current_exe()?;
    let dir = app.parent().unwrap();
    let result = Command::new(dir.join("runtime/pythonw.exe"))
        .args(["-I", "-B", "-c", include_str!("src/desktop.py")])
        .arg(dir.join("veyra-cli.exe"))
        .current_dir(dir)
        .status();
    if !matches!(result, Ok(s) if s.success()) {
        eprintln!("Extract the complete archive before launching VeyraDB.");
        std::process::exit(1);
    }
    Ok(())
}
