from .http_client import fetch_json


def fetch_periods():
    return fetch_json("/rest-drop-down/getperiode")


def fetch_level_data(level, parent, periode):
    if level == "provinsi":
        dropdown_parent = periode
        bridge_parent = "0"
    else:
        dropdown_parent = parent
        bridge_parent = parent

    print(f"Mengambil {level}: parent={parent} periode={periode} ...")
    generic = fetch_json(
        "/rest-drop-down/getwilayah",
        params={"level": level, "parent": dropdown_parent, "periode_merge": periode},
    )
    bridge = fetch_json(
        "/rest-bridging/getwilayah",
        params={"level": level, "parent": bridge_parent, "periode_merge": periode},
    )

    bridge_map = {item.get("kode_bps"): item for item in bridge}
    merged = []
    for item in generic:
        kode = item.get("kode", "")
        bridge_item = bridge_map.get(kode, {})
        merged.append(
            {
                "kode": kode,
                "nama": item.get("nama", ""),
                "kode_bps": bridge_item.get("kode_bps", ""),
                "nama_bps": bridge_item.get("nama_bps", ""),
                "kode_dagri": bridge_item.get("kode_dagri", ""),
                "nama_dagri": bridge_item.get("nama_dagri", ""),
            }
        )

    print(f"  menerima {len(merged)} data untuk {level}")
    return merged
