from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping


IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9_.-]{2,63}$")
NODE_ID_RE = re.compile(r"^[a-z][a-z0-9-]{2,63}$")
SERVICE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
ERROR_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]+$")


@dataclass(frozen=True)
class ValidationIssue:
    path: str
    message: str


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _expect_object(
    value: Any,
    path: str,
    issues: list[ValidationIssue],
    *,
    allowed: set[str] | None = None,
) -> Mapping[str, Any] | None:
    if not isinstance(value, Mapping):
        issues.append(ValidationIssue(path, "must be an object"))
        return None
    if allowed is not None:
        for key in sorted(set(value) - allowed):
            issues.append(ValidationIssue(f"{path}.{key}", "unknown field"))
    return value


def _expect_keys(
    value: Mapping[str, Any],
    required: Iterable[str],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    for key in sorted(set(required) - set(value)):
        issues.append(ValidationIssue(f"{path}.{key}", "required field is missing"))


def _expect_string(
    value: Any,
    path: str,
    issues: list[ValidationIssue],
    *,
    pattern: re.Pattern[str] | None = None,
) -> None:
    if not isinstance(value, str) or not value:
        issues.append(ValidationIssue(path, "must be a non-empty string"))
        return
    if pattern is not None and not pattern.fullmatch(value):
        issues.append(ValidationIssue(path, f"does not match {pattern.pattern}"))


def _expect_enum(
    value: Any,
    allowed: set[str],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    if value not in allowed:
        issues.append(
            ValidationIssue(path, f"must be one of {', '.join(sorted(allowed))}")
        )


def _validate_sensor_manifest(data: Mapping[str, Any]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    top = _expect_object(
        data, "$", issues, allowed={"schema_version", "sensor"}
    )
    if top is None:
        return issues
    _expect_keys(top, {"schema_version", "sensor"}, "$", issues)

    sensor = _expect_object(
        top.get("sensor"),
        "$.sensor",
        issues,
        allowed={
            "id",
            "model",
            "category",
            "transport",
            "measurement",
            "ownership",
            "sampling",
            "health",
            "integration",
        },
    )
    if sensor is None:
        return issues
    _expect_keys(
        sensor,
        {
            "id",
            "model",
            "category",
            "transport",
            "measurement",
            "ownership",
            "sampling",
            "health",
            "integration",
        },
        "$.sensor",
        issues,
    )

    _expect_string(sensor.get("id"), "$.sensor.id", issues, pattern=IDENTIFIER_RE)
    _expect_string(sensor.get("model"), "$.sensor.model", issues)
    _expect_enum(
        sensor.get("category"),
        {"i2c_scalar", "i2c_vector", "adc", "digital", "gpio", "video", "other"},
        "$.sensor.category",
        issues,
    )

    transport = _expect_object(
        sensor.get("transport"),
        "$.sensor.transport",
        issues,
        allowed={"kind", "instance", "address", "channel"},
    )
    if transport is not None:
        _expect_keys(transport, {"kind", "instance"}, "$.sensor.transport", issues)
        _expect_enum(
            transport.get("kind"),
            {"i2c", "gpio", "adc", "spi", "uart", "video", "virtual"},
            "$.sensor.transport.kind",
            issues,
        )
        _expect_string(
            transport.get("instance"), "$.sensor.transport.instance", issues
        )
        if transport.get("kind") == "i2c":
            address = transport.get("address")
            if not isinstance(address, str) or not re.fullmatch(
                r"0x[0-9A-Fa-f]{2,4}", address
            ):
                issues.append(
                    ValidationIssue(
                        "$.sensor.transport.address",
                        "I2C transport requires a hexadecimal address such as 0x40",
                    )
                )
        if "channel" in transport and (
            not _is_int(transport["channel"]) or transport["channel"] < 0
        ):
            issues.append(
                ValidationIssue(
                    "$.sensor.transport.channel",
                    "must be a non-negative integer",
                )
            )

    measurement = _expect_object(
        sensor.get("measurement"),
        "$.sensor.measurement",
        issues,
        allowed={"type", "unit", "minimum", "maximum", "accuracy"},
    )
    if measurement is not None:
        _expect_keys(
            measurement,
            {"type", "unit", "minimum", "maximum"},
            "$.sensor.measurement",
            issues,
        )
        _expect_enum(
            measurement.get("type"),
            {"scalar", "boolean", "vector", "raw"},
            "$.sensor.measurement.type",
            issues,
        )
        _expect_string(
            measurement.get("unit"), "$.sensor.measurement.unit", issues
        )
        minimum = measurement.get("minimum")
        maximum = measurement.get("maximum")
        if not _is_number(minimum):
            issues.append(
                ValidationIssue(
                    "$.sensor.measurement.minimum", "must be a number"
                )
            )
        if not _is_number(maximum):
            issues.append(
                ValidationIssue(
                    "$.sensor.measurement.maximum", "must be a number"
                )
            )
        if _is_number(minimum) and _is_number(maximum) and minimum >= maximum:
            issues.append(
                ValidationIssue(
                    "$.sensor.measurement.maximum",
                    "must be greater than minimum",
                )
            )
        if "accuracy" in measurement and (
            not _is_number(measurement["accuracy"])
            or measurement["accuracy"] <= 0
        ):
            issues.append(
                ValidationIssue(
                    "$.sensor.measurement.accuracy",
                    "must be a positive number",
                )
            )

    ownership = _expect_object(
        sensor.get("ownership"),
        "$.sensor.ownership",
        issues,
        allowed={"device_owner", "service"},
    )
    if ownership is not None:
        _expect_keys(
            ownership,
            {"device_owner", "service"},
            "$.sensor.ownership",
            issues,
        )
        _expect_enum(
            ownership.get("device_owner"),
            {"local", "remote", "shared"},
            "$.sensor.ownership.device_owner",
            issues,
        )
        _expect_string(
            ownership.get("service"), "$.sensor.ownership.service", issues
        )

    sampling = _expect_object(
        sensor.get("sampling"),
        "$.sensor.sampling",
        issues,
        allowed={"mode", "nominal_hz", "timeout_ms"},
    )
    if sampling is not None:
        _expect_keys(
            sampling,
            {"mode", "nominal_hz", "timeout_ms"},
            "$.sensor.sampling",
            issues,
        )
        _expect_enum(
            sampling.get("mode"),
            {"periodic", "on_demand", "event"},
            "$.sensor.sampling.mode",
            issues,
        )
        if not _is_number(sampling.get("nominal_hz")) or sampling.get(
            "nominal_hz", 0
        ) <= 0:
            issues.append(
                ValidationIssue(
                    "$.sensor.sampling.nominal_hz",
                    "must be a positive number",
                )
            )
        if not _is_int(sampling.get("timeout_ms")) or sampling.get(
            "timeout_ms", 0
        ) <= 0:
            issues.append(
                ValidationIssue(
                    "$.sensor.sampling.timeout_ms",
                    "must be a positive integer",
                )
            )

    health = _expect_object(
        sensor.get("health"),
        "$.sensor.health",
        issues,
        allowed={"degraded_after_failures", "offline_after_failures"},
    )
    if health is not None:
        _expect_keys(
            health,
            {"degraded_after_failures", "offline_after_failures"},
            "$.sensor.health",
            issues,
        )
        degraded = health.get("degraded_after_failures")
        offline = health.get("offline_after_failures")
        if not _is_int(degraded) or degraded <= 0:
            issues.append(
                ValidationIssue(
                    "$.sensor.health.degraded_after_failures",
                    "must be a positive integer",
                )
            )
        if not _is_int(offline) or offline <= 1:
            issues.append(
                ValidationIssue(
                    "$.sensor.health.offline_after_failures",
                    "must be an integer greater than 1",
                )
            )
        if _is_int(degraded) and _is_int(offline) and offline <= degraded:
            issues.append(
                ValidationIssue(
                    "$.sensor.health.offline_after_failures",
                    "must be greater than degraded_after_failures",
                )
            )

    integration = _expect_object(
        sensor.get("integration"),
        "$.sensor.integration",
        issues,
        allowed={"driver", "board_binding", "status", "calibration_required"},
    )
    if integration is not None:
        _expect_keys(
            integration,
            {"driver", "board_binding", "status"},
            "$.sensor.integration",
            issues,
        )
        _expect_string(
            integration.get("driver"), "$.sensor.integration.driver", issues
        )
        _expect_string(
            integration.get("board_binding"),
            "$.sensor.integration.board_binding",
            issues,
        )
        _expect_enum(
            integration.get("status"),
            {"design", "host_tested", "board_tested", "released"},
            "$.sensor.integration.status",
            issues,
        )
        if "calibration_required" in integration and not isinstance(
            integration["calibration_required"], bool
        ):
            issues.append(
                ValidationIssue(
                    "$.sensor.integration.calibration_required",
                    "must be a boolean",
                )
            )

    return issues


def _validate_node_profile(data: Mapping[str, Any]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    top = _expect_object(
        data,
        "$",
        issues,
        allowed={"schema_version", "node", "network", "services", "labels"},
    )
    if top is None:
        return issues
    _expect_keys(top, {"schema_version", "node", "services"}, "$", issues)

    node = _expect_object(
        top.get("node"),
        "$.node",
        issues,
        allowed={"id", "hostname", "roles"},
    )
    if node is not None:
        _expect_keys(node, {"id", "hostname", "roles"}, "$.node", issues)
        _expect_string(node.get("id"), "$.node.id", issues, pattern=NODE_ID_RE)
        _expect_string(node.get("hostname"), "$.node.hostname", issues)
        roles = node.get("roles")
        if not isinstance(roles, list) or not roles:
            issues.append(
                ValidationIssue("$.node.roles", "must be a non-empty array")
            )
        else:
            allowed_roles = {
                "coordinator-capable",
                "worker",
                "observer",
                "gateway",
            }
            for index, role in enumerate(roles):
                _expect_enum(
                    role, allowed_roles, f"$.node.roles[{index}]", issues
                )
            if len(set(roles)) != len(roles):
                issues.append(
                    ValidationIssue("$.node.roles", "roles must be unique")
                )

    network = _expect_object(
        top.get("network"),
        "$.network",
        issues,
        allowed={"management_address", "control_address", "data_address"},
    )
    if network is not None:
        for key, value in network.items():
            _expect_string(value, f"$.network.{key}", issues)

    services = top.get("services")
    if not isinstance(services, list) or not services:
        issues.append(
            ValidationIssue("$.services", "must be a non-empty array")
        )
    else:
        names: list[str] = []
        for index, raw_service in enumerate(services):
            service_path = f"$.services[{index}]"
            service = _expect_object(
                raw_service,
                service_path,
                issues,
                allowed={"name", "version", "readiness", "critical"},
            )
            if service is None:
                continue
            _expect_keys(
                service, {"name", "version", "readiness"}, service_path, issues
            )
            name = service.get("name")
            _expect_string(
                name, f"{service_path}.name", issues, pattern=SERVICE_NAME_RE
            )
            if isinstance(name, str):
                names.append(name)
            _expect_string(
                service.get("version"),
                f"{service_path}.version",
                issues,
                pattern=SEMVER_RE,
            )
            readiness = service.get("readiness")
            if not isinstance(readiness, str) or not re.fullmatch(
                r"/[-A-Za-z0-9_./]+", readiness
            ):
                issues.append(
                    ValidationIssue(
                        f"{service_path}.readiness",
                        "must be an absolute health path",
                    )
                )
            if "critical" in service and not isinstance(service["critical"], bool):
                issues.append(
                    ValidationIssue(
                        f"{service_path}.critical", "must be a boolean"
                    )
                )
        if len(names) != len(set(names)):
            issues.append(
                ValidationIssue("$.services", "service names must be unique")
            )

    labels = top.get("labels")
    if labels is not None:
        labels_obj = _expect_object(labels, "$.labels", issues)
        if labels_obj is not None:
            for key, value in labels_obj.items():
                if not isinstance(key, str) or not isinstance(value, str):
                    issues.append(
                        ValidationIssue(
                            "$.labels", "label keys and values must be strings"
                        )
                    )
                    break

    return issues


def _validate_interface_contract(
    data: Mapping[str, Any],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    top = _expect_object(
        data, "$", issues, allowed={"schema_version", "interface"}
    )
    if top is None:
        return issues
    _expect_keys(top, {"schema_version", "interface"}, "$", issues)

    interface = _expect_object(
        top.get("interface"),
        "$.interface",
        issues,
        allowed={
            "name",
            "version",
            "owner",
            "stability",
            "operations",
            "compatibility",
        },
    )
    if interface is None:
        return issues
    _expect_keys(
        interface,
        {"name", "version", "owner", "stability", "operations", "compatibility"},
        "$.interface",
        issues,
    )
    _expect_string(
        interface.get("name"),
        "$.interface.name",
        issues,
        pattern=IDENTIFIER_RE,
    )
    _expect_string(
        interface.get("version"),
        "$.interface.version",
        issues,
        pattern=SEMVER_RE,
    )
    _expect_string(interface.get("owner"), "$.interface.owner", issues)
    _expect_enum(
        interface.get("stability"),
        {"experimental", "stable", "deprecated"},
        "$.interface.stability",
        issues,
    )

    operations = interface.get("operations")
    if not isinstance(operations, list) or not operations:
        issues.append(
            ValidationIssue(
                "$.interface.operations", "must be a non-empty array"
            )
        )
    else:
        operation_names: list[str] = []
        for index, raw_operation in enumerate(operations):
            operation_path = f"$.interface.operations[{index}]"
            operation = _expect_object(
                raw_operation,
                operation_path,
                issues,
                allowed={
                    "name",
                    "mode",
                    "timeout_ms",
                    "idempotency",
                    "retry",
                    "backpressure",
                    "fallback",
                    "errors",
                },
            )
            if operation is None:
                continue
            required = {
                "name",
                "mode",
                "timeout_ms",
                "idempotency",
                "retry",
                "backpressure",
                "fallback",
                "errors",
            }
            _expect_keys(operation, required, operation_path, issues)
            name = operation.get("name")
            _expect_string(
                name, f"{operation_path}.name", issues, pattern=IDENTIFIER_RE
            )
            if isinstance(name, str):
                operation_names.append(name)
            _expect_enum(
                operation.get("mode"),
                {"request_response", "event", "stream"},
                f"{operation_path}.mode",
                issues,
            )
            if not _is_int(operation.get("timeout_ms")) or operation.get(
                "timeout_ms", 0
            ) <= 0:
                issues.append(
                    ValidationIssue(
                        f"{operation_path}.timeout_ms",
                        "must be a positive integer",
                    )
                )
            idempotency = operation.get("idempotency")
            _expect_enum(
                idempotency,
                {"required", "supported", "forbidden"},
                f"{operation_path}.idempotency",
                issues,
            )

            retry = _expect_object(
                operation.get("retry"),
                f"{operation_path}.retry",
                issues,
                allowed={"max_attempts", "backoff_ms"},
            )
            if retry is not None:
                _expect_keys(
                    retry,
                    {"max_attempts", "backoff_ms"},
                    f"{operation_path}.retry",
                    issues,
                )
                attempts = retry.get("max_attempts")
                backoff = retry.get("backoff_ms")
                if not _is_int(attempts) or not 1 <= attempts <= 5:
                    issues.append(
                        ValidationIssue(
                            f"{operation_path}.retry.max_attempts",
                            "must be an integer from 1 to 5",
                        )
                    )
                if not _is_int(backoff) or backoff < 0:
                    issues.append(
                        ValidationIssue(
                            f"{operation_path}.retry.backoff_ms",
                            "must be a non-negative integer",
                        )
                    )
                if idempotency == "forbidden" and attempts != 1:
                    issues.append(
                        ValidationIssue(
                            f"{operation_path}.retry.max_attempts",
                            "non-idempotent operations cannot be retried",
                        )
                    )

            _expect_enum(
                operation.get("backpressure"),
                {"reject", "queue", "shed", "block_with_deadline"},
                f"{operation_path}.backpressure",
                issues,
            )
            _expect_enum(
                operation.get("fallback"),
                {"local", "alternate_node", "fail", "degrade"},
                f"{operation_path}.fallback",
                issues,
            )
            errors = operation.get("errors")
            if not isinstance(errors, list) or not errors:
                issues.append(
                    ValidationIssue(
                        f"{operation_path}.errors",
                        "must be a non-empty array",
                    )
                )
            else:
                for error_index, error in enumerate(errors):
                    if not isinstance(error, str) or not ERROR_CODE_RE.fullmatch(
                        error
                    ):
                        issues.append(
                            ValidationIssue(
                                f"{operation_path}.errors[{error_index}]",
                                "must be an uppercase error code",
                            )
                        )
                if len(errors) != len(set(errors)):
                    issues.append(
                        ValidationIssue(
                            f"{operation_path}.errors",
                            "error codes must be unique",
                        )
                    )
        if len(operation_names) != len(set(operation_names)):
            issues.append(
                ValidationIssue(
                    "$.interface.operations",
                    "operation names must be unique",
                )
            )

    compatibility = _expect_object(
        interface.get("compatibility"),
        "$.interface.compatibility",
        issues,
        allowed={"minimum_peer_major", "capabilities"},
    )
    if compatibility is not None:
        _expect_keys(
            compatibility,
            {"minimum_peer_major", "capabilities"},
            "$.interface.compatibility",
            issues,
        )
        minimum = compatibility.get("minimum_peer_major")
        if not _is_int(minimum) or minimum < 0:
            issues.append(
                ValidationIssue(
                    "$.interface.compatibility.minimum_peer_major",
                    "must be a non-negative integer",
                )
            )
        capabilities = compatibility.get("capabilities")
        if not isinstance(capabilities, list):
            issues.append(
                ValidationIssue(
                    "$.interface.compatibility.capabilities",
                    "must be an array",
                )
            )
        else:
            for index, capability in enumerate(capabilities):
                if not isinstance(capability, str) or not IDENTIFIER_RE.fullmatch(
                    capability
                ):
                    issues.append(
                        ValidationIssue(
                            f"$.interface.compatibility.capabilities[{index}]",
                            "must be a capability identifier",
                        )
                    )
            if len(capabilities) != len(set(capabilities)):
                issues.append(
                    ValidationIssue(
                        "$.interface.compatibility.capabilities",
                        "capabilities must be unique",
                    )
                )

    return issues


def validate_document(data: Any) -> list[ValidationIssue]:
    if not isinstance(data, Mapping):
        return [ValidationIssue("$", "document root must be an object")]
    schema_version = data.get("schema_version")
    if schema_version == "edgekit.sensor/1.0":
        return _validate_sensor_manifest(data)
    if schema_version == "edgekit.node/1.0":
        return _validate_node_profile(data)
    if schema_version == "edgekit.interface/1.0":
        return _validate_interface_contract(data)
    return [
        ValidationIssue(
            "$.schema_version",
            "unsupported or missing schema_version",
        )
    ]


def validate_tree(root: Path) -> list[tuple[Path, list[ValidationIssue]]]:
    results: list[tuple[Path, list[ValidationIssue]]] = []
    files = [root] if root.is_file() else sorted(root.rglob("*.json"))
    for path in files:
        if path.name.endswith(".schema.json"):
            continue
        try:
            document = load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            results.append(
                (path, [ValidationIssue("$", f"cannot load JSON: {exc}")])
            )
            continue
        results.append((path, validate_document(document)))
    return results
