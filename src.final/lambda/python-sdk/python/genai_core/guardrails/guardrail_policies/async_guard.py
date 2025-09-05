import asyncio
from typing import Dict, Any, Optional, List
from guardrails import Guard
# from guardrails.types import ValidationOutcome
# from guardrails.validation_outcome import ValidationOutcome as ConcreteValidationOutcome
from guardrails.classes.validation_outcome import ValidationOutcome
# from guardrails.validator_base import ValidatorResult
# from guardrails.classes import FailResult, ValidationResult

class AsyncGuard(Guard):
    async def async_validate(
        self,
        llm_output: str,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> ValidationOutcome:
        """Async version of validate method"""
        self._fill_validator_map()
        self._fill_validators()

        metadata = metadata or {}

        # Separate async and sync validators
        async_validators = [v for v in self._validators if hasattr(v, 'async_validate')]
        sync_validators = [v for v in self._validators if not hasattr(v, 'async_validate')]

        validation_results = []

        # Run async validators in parallel
        if async_validators:
            async_tasks = [
                validator.async_validate(llm_output, metadata)
                for validator in async_validators
            ]
            async_results = await asyncio.gather(*async_tasks, return_exceptions=True)
            validation_results.extend(async_results)

        # Run sync validators sequentially (or use thread pool if needed)
        if sync_validators:
            for validator in sync_validators:
                try:
                    # Call the validator's validate method directly
                    result = validator.validate(llm_output, metadata)
                    validation_results.append(result)
                except Exception as e:
                    validation_results.append(e)

        # Process results and create ValidationOutcome
        return self._process_validation_results(llm_output, validation_results, metadata, **kwargs)

    def _process_validation_results(
        self,
        llm_output: str,
        results: List,
        metadata: Dict[str, Any],
        **kwargs
    ) -> ValidationOutcome:
        """Process validation results and return ValidationOutcome"""
        validation_passed = True
        validated_output = llm_output
        validation_summaries = []
        failed_validations = []

        for result in results:
            if isinstance(result, Exception):
                validation_passed = False
                failed_validations.append(str(result))
                continue

            # Handle ValidationResult objects
            if hasattr(result, 'outcome'):
                if result.outcome == "fail":
                    validation_passed = False

                if hasattr(result, 'fixed_value') and result.fixed_value is not None:
                    validated_output = result.fixed_value

                if hasattr(result, 'error_message') and result.error_message:
                    failed_validations.append(result.error_message)

            # Handle validation summaries
            if hasattr(result, 'validation_summaries') and result.validation_summaries:
                validation_summaries.extend(result.validation_summaries)

        # Create ValidationOutcome using the Guard's internal structure
        try:
            # Use Guard's built-in ValidationOutcome creation if available
            # return ConcreteValidationOutcome(
            return ValidationOutcome(
                validation_passed=validation_passed,
                validated_output=validated_output,
                validation_summaries=validation_summaries,
                error_spans=getattr(self, '_error_spans', []),
                reask=None
            )
        except Exception:
            # Fallback: create a simple object with required attributes
            class SimpleValidationOutcome:
                def __init__(self, validation_passed, validated_output, validation_summaries):
                    self.validation_passed = validation_passed
                    self.validated_output = validated_output
                    self.validation_summaries = validation_summaries
                    self.error_spans = []
                    self.reask = None

            return SimpleValidationOutcome(
                validation_passed=validation_passed,
                validated_output=validated_output,
                validation_summaries=validation_summaries
            )

    async def async_validate_with_thread_pool(
        self,
        llm_output: str,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> ValidationOutcome:
        """Alternative implementation using thread pool for sync validators"""
        self._fill_validator_map()
        self._fill_validators()

        metadata = metadata or {}

        # Separate async and sync validators
        async_validators = [v for v in self._validators if hasattr(v, 'async_validate')]
        sync_validators = [v for v in self._validators if not hasattr(v, 'async_validate')]

        tasks = []

        # Add async validator tasks
        for validator in async_validators:
            task = validator.async_validate(llm_output, metadata)
            tasks.append(task)

        # Add sync validator tasks using thread pool
        if sync_validators:
            loop = asyncio.get_running_loop()
            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=len(sync_validators)) as executor:
                for validator in sync_validators:
                    task = loop.run_in_executor(
                        executor,
                        validator.validate,
                        llm_output,
                        metadata
                    )
                    tasks.append(task)

        # Run all tasks in parallel
        if tasks:
            validation_results = await asyncio.gather(*tasks, return_exceptions=True)
        else:
            validation_results = []

        # Process results and create ValidationOutcome
        return self._process_validation_results(llm_output, validation_results, metadata, **kwargs)
