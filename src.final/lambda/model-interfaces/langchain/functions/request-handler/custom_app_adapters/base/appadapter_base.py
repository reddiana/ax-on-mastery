class AppAdapter:
    def __init__(
            self,
            user_id,
            user_groups,
            disable_streaming=False,
            model_kwargs={},
    ):
        self.user_id = user_id
        self.user_groups = user_groups
        self.disable_streaming = disable_streaming
        self.model_kwargs = model_kwargs

    def get_prompt(self, custom_prompt=None):
        raise NotImplementedError("run method must be implemented in child class")

    def run(self, prompt):
        raise NotImplementedError("run method must be implemented in child class")
