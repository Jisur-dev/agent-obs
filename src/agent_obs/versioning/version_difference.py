
from dataclasses import fields, is_dataclass

from .repository import Version, ConfigurationDiff


class VersionDifferenceCalculator:
    """Calculates precise differences between two agent configurations."""

    @staticmethod
    def _compare_values(value_a, value_b, path, differences):
        """Compare two values according to their types

        Args:
            value_a: The old configuration value
            value_b: The new configuration value
            path (str): The name or path of the parameter
            differences (dict): Stores the detected differences
        """

        # Check if the values have different types
        if type(value_a) is not type(value_b):
            differences[path] = (value_a, value_b)
            return

        # Compare dataclass attributes individually
        if is_dataclass(value_a) and not isinstance(value_a, type):
            for field in fields(value_a):
                name = field.name

                old_value = getattr(value_a, name)
                new_value = getattr(value_b, name)

                VersionDifferenceCalculator._compare_values(
                    old_value,
                    new_value,
                    f"{path}.{name}" if path else name,
                    differences
                )

        # Compare dictionaries key by key
        elif isinstance(value_a, dict):
            all_keys = value_a.keys() | value_b.keys()

            for key in all_keys:
                old_value = value_a.get(key, "<missing>")
                new_value = value_b.get(key, "<missing>")

                VersionDifferenceCalculator._compare_values(
                    old_value,
                    new_value,
                    f"{path}.{key}",
                    differences
                )

        # Compare list elements one by one
        elif isinstance(value_a, list):
            max_length = max(len(value_a), len(value_b))

            for index in range(max_length):
                old_value = (
                    value_a[index] if index < len(value_a)
                    else "<missing>"
                )

                new_value = (
                    value_b[index] if index < len(value_b)
                    else "<missing>"
                )

                VersionDifferenceCalculator._compare_values(
                    old_value,
                    new_value,
                    f"{path}[{index}]",
                    differences
                )

        # Compare simple values directly
        elif value_a != value_b:
            differences[path] = (value_a, value_b)

    @staticmethod
    def compare(version_a: Version, version_b: Version):
        """Compare two versions and return their configuration differences.

        Args:
            version_a (Version): The first version.
            version_b (Version): The second version.

        Returns:
            ConfigurationDiff: The changed fields and their old/new values.
        """

        # Validate the input versions
        if not isinstance(version_a, Version):
            raise TypeError("version_a must be an instance of Version.")

        if not isinstance(version_b, Version):
            raise TypeError("version_b must be an instance of Version.")

        # Validate the configurations
        if not is_dataclass(version_a.configuration):
            raise TypeError("version_a configuration must be a dataclass.")

        if not is_dataclass(version_b.configuration):
            raise TypeError("version_b configuration must be a dataclass.")

        differences = {}

        # Compare all configuration parameters recursively
        VersionDifferenceCalculator._compare_values(
            version_a.configuration,
            version_b.configuration,
            "",
            differences
        )

        return ConfigurationDiff(
            version_a=version_a.version_id,
            version_b=version_b.version_id,
            changed_fields=differences,
        )
