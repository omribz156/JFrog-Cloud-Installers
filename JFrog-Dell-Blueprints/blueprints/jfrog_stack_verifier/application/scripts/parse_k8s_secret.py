#!/usr/bin/env python3
# Copyright (c) 2026 JFrog Ltd. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0.
# See LICENSE file in the project root for full license information.
"""Parse the DAP k8s credentials secret into a Kubernetes plugin client_config.

Stores the result on the runtime properties of the calling node so the
Kubernetes plugin can use it via get_attribute.
"""

import json

from dell import ctx
from dell.state import ctx_parameters as inputs
from dell.manager import get_rest_client


def _load_secret(secret_name):
    client = get_rest_client()
    try:
        raw = client.secrets.get(secret_name).value
    except Exception as exc:
        raise ValueError(
            f"Secret '{secret_name}' not found or inaccessible: {exc}"
        ) from exc
    if raw is None or raw == "":
        raise ValueError(f"Secret '{secret_name}': value is empty")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Secret '{secret_name}': not valid JSON ({exc})"
            ) from exc
    raise ValueError(
        f"Secret '{secret_name}': unexpected value type {type(raw).__name__}"
    )


def main():
    secret_name = inputs["k8s_credentials"]
    ctx.logger.info("Loading k8s credentials from secret %r", secret_name)
    data = _load_secret(secret_name)

    client_config = {}
    if "host" in data:
        client_config["host"] = data["host"]
    if "port" in data:
        client_config["port"] = data["port"]
    if "ssl_ca_cert" in data:
        client_config["ssl_ca_cert"] = data["ssl_ca_cert"]
    if "token" in data:
        client_config["api_key"] = data["token"]
    if "client_certificate_data" in data:
        client_config["client_certificate_data"] = data[
            "client_certificate_data"
        ]
    if "client_key_data" in data:
        client_config["client_key_data"] = data["client_key_data"]
    if "verify_ssl" in data:
        client_config["verify_ssl"] = data["verify_ssl"]

    cfg = data.get("configuration") or {}
    proxy = cfg.get("proxy_settings") if isinstance(cfg, dict) else None
    if isinstance(proxy, dict):
        client_config.setdefault("configuration", {})
        client_config["configuration"]["proxy_settings"] = {
            "disable": bool(proxy.get("disable", False)),
            "auto_resolve": bool(proxy.get("auto_resolve", True)),
        }

    ctx.instance.runtime_properties["k8s_client_config"] = client_config
    ctx.logger.info("k8s client_config built (host=%s)",
                    client_config.get("host", "<unset>"))


if __name__ == "__main__":
    main()
