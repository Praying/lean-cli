# QUANTCONNECT.COM - Democratizing Finance, Empowering Individuals.
# Lean CLI v1.0. Copyright 2021 QuantConnect Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from abc import ABC
from datetime import datetime
from enum import Enum
from typing import List, Any, Optional, Dict

from click import prompt

from lean.click import DateParameter
from lean.container import container
from lean.models.logger import Option
from lean.models.pydantic import WrappedBaseModel, field_validator

class OptionResult(WrappedBaseModel):
    """The OptionResult class represents an option's result with an internal value and a display-friendly label."""
    value: Any
    label: str


class DatasetCondition(WrappedBaseModel, ABC):
    def check(self, option_results: Dict[str, OptionResult]) -> bool:
        """Evaluates the condition against a set of options.

        If there is not enough information because of missing options the condition evaluates to True.

        :param option_results: the option id -> option result dictionary to evaluate against
        :return: False if the condition definitely
        """
        raise NotImplementedError()


class DatasetOneOfCondition(DatasetCondition):
    option: str
    values: List[str]

    def check(self, option_results: Dict[str, OptionResult]) -> bool:
        if self.option not in option_results:
            return True
        # TODO: bug? ^ returns true even if option hasn't been resolved

        return option_results[self.option].value in self.values


class DatasetOrCondition(DatasetCondition):
    options: List[DatasetCondition]

    def check(self, option_results: Dict[str, OptionResult]) -> bool:
        # Check each option, if any return true then its true
        for option in self.options:
            if option.check(option_results):
                return True

        return False


class DatasetAndCondition(DatasetCondition):
    options: List[DatasetCondition]

    def check(self, option_results: Dict[str, OptionResult]) -> bool:
        # Check each option, if any return false, then its false
        for option in self.options:
            if not option.check(option_results):
                return False

        return True


class DatasetOption(WrappedBaseModel, ABC):
    id: str
    label: str
    description: str
    condition: Optional[DatasetCondition] = None

    @field_validator("condition", mode="before")
    @classmethod
    def parse_condition(cls, value: Optional[Any]) -> Any:
        if value is None or isinstance(value, DatasetCondition):
            return value

        condition_types = {
            "oneof": DatasetOneOfCondition,
            "and": DatasetAndCondition,
            "or": DatasetOrCondition
        }

        conditionType = value["type"].lower()

        # Special AND/OR (Composition of conditions)
        if conditionType == "and" or conditionType == "or" :
            for i in range(0, len(value["options"])):
                option = value["options"][i]

                # Recurse as needed to flush out conditional tree
                value["options"][i] = cls.parse_condition(option)

        return condition_types[conditionType](**value)

    def configure_interactive(self) -> OptionResult:
        """Prompt the user for input to configure this option.

        :return: the parsed result
        """
        raise NotImplementedError()

    def configure_non_interactive(self, user_input: str) -> OptionResult:
        """Parses user input without prompting for anything.

        Raises a ValueError with a descriptive error message if the given input is invalid.

        :param user_input: the input given by the user
        :return: the parsed result
        """
        raise NotImplementedError()

    def get_placeholder(self) -> str:
        """Returns the placeholder of this option.

        :return: the value to show in the place of "value" when documenting this option as "--id <value>"
        """
        raise NotImplementedError()


class DatasetTextOptionTransform(str, Enum):
    Lowercase = "lowercase"
    Uppercase = "uppercase"

    def apply(self, value: str) -> str:
        if self == DatasetTextOptionTransform.Lowercase:
            return value.lower()
        elif self == DatasetTextOptionTransform.Uppercase:
            return value.upper()


class DatasetTextOption(DatasetOption):
    transform: DatasetTextOptionTransform
    multiple: bool = False

    def configure_interactive(self) -> OptionResult:
        prompt_to_show = self.label
        if self.multiple:
            prompt_to_show += " (comma-separated)"

        user_input = prompt(prompt_to_show)
        return self.configure_non_interactive(user_input)

    def configure_non_interactive(self, user_input: str) -> OptionResult:
        if len(user_input.strip()) == 0:
            raise ValueError("Value cannot be a blank string")

        if self.multiple:
            parts = [v.strip() for v in user_input.split(",") if v.strip() != ""]
            value = [self.transform.apply(p) for p in parts]
            label = ", ".join(parts)
        else:
            value = self.transform.apply(user_input)
            label = user_input

        return OptionResult(value=value, label=label)

    def get_placeholder(self) -> str:
        if self.multiple:
            return "values"
        else:
            return "value"


class DatasetSelectOption(DatasetOption):
    choices: Dict[str, str]

    def configure_interactive(self) -> OptionResult:
        logger = container.logger

        keys = list(self.choices.keys())

        if len(keys) <= 5:
            key = logger.prompt_list(self.label, [Option(id=key, label=key) for key in keys])
        else:
            while True:
                user_input = prompt(f"{self.label} (example: {min(keys, key=len)})")

                key = next((key for key in keys if key.lower() == user_input.lower()), None)
                if key is not None:
                    break

                logger.info(f"Error: '{user_input}' is not a valid option")

        return OptionResult(value=self.choices[key], label=key)

    def configure_non_interactive(self, user_input: str) -> OptionResult:
        keys = list(self.choices.keys())

        key = next((key for key in keys if key.lower() == user_input.lower()), None)
        if key is None:
            error = f"'{user_input}' is not a valid option"

            if len(keys) <= 5:
                error += f", please choose one of the following: {', '.join(keys)}"
            else:
                error += f", please specify a value like '{min(keys, key=len)}'"

            raise ValueError(error)

        return OptionResult(value=self.choices[key], label=key)

    def get_placeholder(self) -> str:
        keys = list(self.choices.keys())

        if len(keys) <= 5:
            return "|".join(keys)
        else:
            return f"value (example: {min(keys, key=len)})"


class DatasetDateOption(DatasetOption):
    start_end: bool = False

    def configure_interactive(self) -> OptionResult:
        date = prompt(f"{self.label} (yyyyMMdd)", type=DateParameter())
        return OptionResult(value=date, label=date.strftime("%Y-%m-%d"))

    def configure_interactive_with_default(self, default_date: str) -> OptionResult:
        date = prompt(f"{self.label} (yyyyMMdd) or just press Enter to use the default date [{default_date}]",
                      show_default=False, default=default_date, type=DateParameter())
        return OptionResult(value=date, label=date.strftime("%Y-%m-%d"))

    def configure_non_interactive(self, user_input: str) -> OptionResult:
        for date_format in ["%Y%m%d", "%Y-%m-%d"]:
            try:
                date = datetime.strptime(user_input, date_format)
                return OptionResult(value=date, label=date.strftime("%Y-%m-%d"))
            except ValueError:
                pass

        raise ValueError(f"'{user_input}' does not match the yyyyMMdd format")

    def get_placeholder(self) -> str:
        return "yyyyMMdd"
