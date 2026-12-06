import ipaddress
import socket
import ssl

import dns.exception
import dns.resolver


class InvalidTargetError(ValueError):
    """Raised when a target is not a valid public hostname."""


def validate_hostname(hostname: str) -> str:
    value = hostname.strip().rstrip(".").lower()
    if not value or len(value) > 253 or any(ch.isspace() for ch in value):
        raise InvalidTargetError("A valid public hostname is required.")
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        address = None
    if address is not None:
        if not address.is_global:
            raise InvalidTargetError("Private, loopback, and reserved IP addresses are not allowed.")
        raise InvalidTargetError("Please provide a hostname rather than an IP address.")
    labels = value.split(".")
    if len(labels) < 2 or any(
        not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
        or not all(ch.isalnum() or ch == "-" for ch in label)
        for label in labels
    ):
        raise InvalidTargetError("The hostname format is invalid.")
    return value


def lookup_dns(hostname: str, timeout: float, max_records: int) -> dict[str, list[str]]:
    target = validate_hostname(hostname)
    resolver = dns.resolver.Resolver()
    resolver.timeout = timeout
    resolver.lifetime = timeout
    records: dict[str, list[str]] = {"A": [], "AAAA": []}
    for record_type in records:
        try:
            answers = resolver.resolve(target, record_type, raise_on_no_answer=False)
            if answers.rrset:
                records[record_type] = sorted({answer.to_text() for answer in answers})[:max_records]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
            continue
    return records


def inspect_tls(hostname: str, timeout: float) -> dict[str, str | None]:
    target = validate_hostname(hostname)
    context = ssl.create_default_context()
    with socket.create_connection((target, 443), timeout=timeout) as raw_socket:
        with context.wrap_socket(raw_socket, server_hostname=target) as tls_socket:
            certificate = tls_socket.getpeercert()

    def common_name(parts: tuple) -> str | None:
        for group in parts:
            for key, value in group:
                if key == "commonName":
                    return value
        return None

    return {
        "hostname": target,
        "subject": common_name(certificate.get("subject", ())),
        "issuer": common_name(certificate.get("issuer", ())),
        "not_before": certificate.get("notBefore"),
        "not_after": certificate.get("notAfter"),
        "serial_number": certificate.get("serialNumber"),
    }
