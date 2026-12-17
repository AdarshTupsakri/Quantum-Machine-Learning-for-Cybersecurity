from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
ARTIFACTS = ROOT / "artifacts"

COLUMNS_41 = [
    "duration","protocol_type","service","flag","src_bytes","dst_bytes","land","wrong_fragment",
    "urgent","hot","num_failed_logins","logged_in","num_compromised","root_shell","su_attempted",
    "num_root","num_file_creations","num_shells","num_access_files","num_outbound_cmds",
    "is_host_login","is_guest_login","count","srv_count","serror_rate","srv_serror_rate",
    "rerror_rate","srv_rerror_rate","same_srv_rate","diff_srv_rate","srv_diff_host_rate",
    "dst_host_count","dst_host_srv_count","dst_host_same_srv_rate","dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate","dst_host_srv_diff_host_rate","dst_host_serror_rate",
    "dst_host_srv_serror_rate","dst_host_rerror_rate","dst_host_srv_rerror_rate",
]
COLUMNS_43 = COLUMNS_41 + ["attack_name", "difficulty"]
CATEGORICAL = ["protocol_type", "service", "flag"]
NUMERIC = [c for c in COLUMNS_41 if c not in CATEGORICAL]
SEEDS = [0, 1, 2]
N_SWEEP = [50, 150, 300]
VAL_SEED = 999
TEST_SEED = 1234
MI_REDUNDANCY_THRESHOLD = 0.9

ATTACK_FAMILIES = {
    "normal": "normal",
}
for name in ["back","land","neptune","pod","smurf","teardrop","apache2","mailbomb","processtable","udpstorm","worm"]:
    ATTACK_FAMILIES[name] = "DoS"
for name in ["ipsweep","nmap","portsweep","satan","mscan","saint"]:
    ATTACK_FAMILIES[name] = "Probe"
for name in ["ftp_write","guess_passwd","imap","multihop","named","phf","sendmail","snmpgetattack","snmpguess","spy","warezclient","warezmaster","xlock","xsnoop","httptunnel","worm"]:
    ATTACK_FAMILIES[name] = "R2L"
for name in ["buffer_overflow","loadmodule","perl","ps","rootkit","sqlattack","xterm"]:
    ATTACK_FAMILIES[name] = "U2R"
