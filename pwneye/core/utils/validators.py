import re

def validate_ip_or_domain(value: str) -> str:
    """
    Validate that the provided value is a valid IP address, fully qualified domain name (FQDN),
    or short hostname. Trailing dots are not allowed.

    :param value: The input string to validate.
    :return: The validated IP or domain.
    """
    ip_regex = re.compile(r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$")
    hostname_regex = re.compile(
        r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63})*$"
    )

    if value.endswith("."):
        raise ValueError("Trailing dots are not allowed.")

    if ip_regex.match(value) or hostname_regex.match(value):
        return value

    raise ValueError("Must be a valid IP address or hostname.")

def validate_hex_color(value: str) -> str:
    """
    Validate a hexadecimal color in RRGGBB or #RRGGBB form.

    :param value: The input string to validate.
    :return: The normalized lowercase hexadecimal color without the leading '#'.
    """
    normalized = value.strip().lstrip("#")
    if len(normalized) != 6:
        raise ValueError("must be a hex color like #FF0000")

    try:
        int(normalized[0:2], 16)
        int(normalized[2:4], 16)
        int(normalized[4:6], 16)
    except ValueError:
        raise ValueError("must be a hex color like #FF0000")

    return normalized.lower()

def validate_bg_color(value: str) -> str:
    """
    Validate a background color: a hex color like #RRGGBB, or 'none' for a
    transparent background.

    :param value: The input string to validate.
    :return: The normalized hex color, or the literal 'none'.
    """
    if value.strip().lower() in ("none", "transparent"):
        return "none"

    return validate_hex_color(value)

def validate_font_size(value: str) -> int:
    """
    Validate an OSD font size as a positive integer number of points.

    :param value: The input string to validate.
    :return: The validated font size.
    """
    try:
        size = int(value)
    except ValueError:
        raise ValueError("must be a positive integer")

    if size < 1:
        raise ValueError("must be a positive integer")

    return size

def validate_port(value: str) -> int:
    """
    Validate that the provided value is a valid TCP port.

    :param value: The input string to validate.
    :return: The validated port as an integer.
    """
    try:
        port = int(value)
    except ValueError:
        raise ValueError("must be an integer between 1 and 65535")

    if 1 <= port <= 65535:
        return port

    raise ValueError("must be an integer between 1 and 65535")