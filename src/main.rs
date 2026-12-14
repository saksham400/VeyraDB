use std::{
    collections::BTreeMap,
    fs::{self, File},
    io::{self, Read, Write},
    path::Path,
};

type Records = BTreeMap<String, String>;
fn invalid() -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, "Invalid VeyraDB file")
}
fn field(data: &mut &[u8]) -> io::Result<String> {
    let mut n = [0; 4];
    data.read_exact(&mut n)?;
    let bytes = data
        .split_off(..u32::from_le_bytes(n) as usize)
        .ok_or_else(invalid)?;
    String::from_utf8(bytes.to_vec()).map_err(|_| invalid())
}
fn load(path: &Path) -> io::Result<Records> {
    let mut rows = Records::new();
    let bytes = match fs::read(path) {
        Ok(b) => b,
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(rows),
        Err(e) => return Err(e),
    };
    let mut data = bytes.strip_prefix(b"VDB1").ok_or_else(invalid)?;
    while !data.is_empty() {
        let key = field(&mut data)?;
        let value = field(&mut data)?;
        if key.is_empty() || rows.insert(key, value).is_some() {
            return Err(invalid());
        }
    }
    Ok(rows)
}
fn change(path: &Path, key: &str, value: Option<&str>) -> io::Result<()> {
    if key.is_empty() || key.chars().any(char::is_whitespace) {
        return Err(io::Error::other("Use a key without spaces"));
    }
    let lock = File::options()
        .write(true)
        .create(true)
        .truncate(false)
        .open(path.with_extension("vdb.lock"))?;
    lock.lock()?;
    let mut rows = load(path)?;
    if let Some(v) = value {
        rows.insert(key.into(), v.into());
    } else if rows.remove(key).is_none() {
        return Err(io::Error::other("Key not found"));
    }
    let temp = path.with_extension("vdb.tmp");
    let mut f = File::create(&temp)?;
    f.write_all(b"VDB1")?;
    for (k, v) in rows {
        for s in [k, v] {
            let len = u32::try_from(s.len()).map_err(|_| invalid())?;
            f.write_all(&len.to_le_bytes())?;
            f.write_all(s.as_bytes())?;
        }
    }
    f.sync_all()?;
    fs::rename(temp, path)
}
fn shell(path: &Path) -> io::Result<()> {
    println!("SET key value | GET key | DEL key | LIST | EXIT");
    loop {
        print!("veyra> ");
        io::stdout().flush()?;
        let mut line = String::new();
        if io::stdin().read_line(&mut line)? == 0 {
            break;
        }
        let mut parts = line.trim_end_matches(['\n', '\r']).splitn(3, ' ');
        let (cmd, key, value) = (
            parts.next().unwrap().to_uppercase(),
            parts.next(),
            parts.next(),
        );
        let result = match (cmd.as_str(), key, value) {
            ("EXIT", None, None) => break,
            ("SET", Some(k), Some(v)) => change(path, k, Some(v)),
            ("DEL", Some(k), None) => change(path, k, None),
            ("GET", Some(k), None) => {
                match load(path)?.get(k) {
                    Some(v) => println!("{v:?}"),
                    None => println!("Key not found"),
                }
                continue;
            }
            ("LIST", None, None) => {
                for (k, v) in load(path)? {
                    println!("{k:?} = {v:?}")
                }
                continue;
            }
            _ => {
                println!("Check command syntax");
                continue;
            }
        };
        match result {
            Ok(()) => println!("OK"),
            Err(e) => eprintln!("{e}"),
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let path = Path::new("data.vdb");
    match std::env::args().nth(1).as_deref() {
        Some("cli") => shell(path),
        Some("gui") | None => {
            let status =
                std::process::Command::new(if cfg!(windows) { "python" } else { "python3" })
                    .args(["-I", "-c", include_str!("desktop.py")])
                    .arg(std::env::current_exe()?)
                    .status()
                    .map_err(|e| io::Error::other(format!("Install Python 3 and Tk. {e}")))?;
            if !status.success() {
                return Err(io::Error::other("Desktop exited with an error"));
            }
            Ok(())
        }
        // The desktop exchanges JSON over pipes. Values never appear in process arguments.
        Some("records") => {
            let mut input = String::new();
            io::stdin().read_to_string(&mut input)?;
            if !input.is_empty() {
                let (key, value): (String, Option<String>) = serde_json::from_str(&input)?;
                change(path, &key, value.as_deref())?;
            }
            serde_json::to_writer(io::stdout(), &load(path)?)?;
            Ok(())
        }
        _ => Err(io::Error::other("Choose gui or cli")),
    }
}
#[test]
fn round_trip() -> io::Result<()> {
    let dir = std::env::temp_dir().join(format!("veyra-{}", std::process::id()));
    fs::create_dir(&dir)?;
    let path = dir.join("data.vdb");
    change(&path, "name", Some("Ada"))?;
    change(&path, "name", Some("雪\n🌱"))?;
    assert_eq!(load(&path)?["name"], "雪\n🌱");
    assert!(change(&path, "", Some("x")).is_err());
    change(&path, "name", None)?;
    assert!(load(&path)?.is_empty());
    fs::write(&path, b"VDB1\x02")?;
    assert!(change(&path, "name", Some("x")).is_err());
    assert_eq!(fs::read(&path)?, b"VDB1\x02");
    fs::remove_dir_all(dir)
}
