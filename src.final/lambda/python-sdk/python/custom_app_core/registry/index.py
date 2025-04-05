import re


class AdapterRegistry:
    def __init__(self):
        # The registry is a dictionary where:
        # Keys are compiled regular expressions
        # Values are application names
        self.registry = {}

    def register(self, regex, application_name):
        # Compiles the regex and stores it in the registry
        self.registry[re.compile(regex)] = application_name

    def get_adapter(self, application_name):
        # Iterates over the registered regexes
        for regex, adapter in self.registry.items():
            # If a match is found, returns the associated application name.
            if regex.match(application_name):
                return adapter
        # If no match is found, returns None
        # raise ValueError(
        #     f"Adapter for custom application {application_name} not found in registry. "
        #     + f"Available custom application adapters: {self.registry}"
        # )
        return None
