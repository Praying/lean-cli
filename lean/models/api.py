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

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from lean.models.pydantic import WrappedBaseModel


class QCParameter(WrappedBaseModel):
    key: str
    value: str
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    type: Optional[str] = None


class QCLanguage(str, Enum):
    CSharp = "C#"
    FSharp = "F#"
    VisualBasic = "VB"
    Java = "Ja"
    Python = "Py"


class QCBacktest(WrappedBaseModel):
    backtestId: str
    projectId: int
    status: str
    name: str
    note: Optional[str] = None
    created: datetime
    completed: bool
    progress: float
    result: Optional[Any] = None
    error: Optional[str] = None
    stacktrace: Optional[str] = None
    runtimeStatistics: Optional[Dict[str, str]] = None
    statistics: Optional[Union[Dict[str, str], List[Any]]] = None
    totalPerformance: Optional[Any] = None
    backtestStart: Optional[Any] = None
    backtestEnd: Optional[Any] = None
    charts: Optional[Union[Dict[str, Any], List[Any]]] = None
    parameterSet: Optional[Any] = None

    def get_statistics_table(self):
        """Converts the statistics into a pretty table.

        :return: a table containing all statistics
        """
        from rich import box
        from rich.table import Table
        from rich.text import Text

        stats = []

        for key, value in self.runtimeStatistics.items():
            stats.append(key)

            if "-" in value:
                stats.append(Text.from_markup(f"[red]{value}[/red]"))
            elif any(char.isdigit() and int(char) > 0 for char in value):
                stats.append(Text.from_markup(f"[green]{value}[/green]"))
            else:
                stats.append(value)

        if len(stats) % 4 != 0:
            stats.extend(["", ""])

        end_of_first_section = len(stats)

        for key, value in self.statistics.items():
            stats.extend([key, value])

        if len(stats) % 4 != 0:
            stats.extend(["", ""])

        table = Table(box=box.SQUARE)
        table.add_column("Statistic", overflow="fold")
        table.add_column("Value", overflow="fold")
        table.add_column("Statistic", overflow="fold")
        table.add_column("Value", overflow="fold")

        for i in range(int(len(stats) / 4)):
            start = i * 4
            end = (i + 1) * 4
            table.add_row(*stats[start:end], end_section=end_of_first_section == end)

        return table


class QCDataType(str, Enum):
    Trade = "Trade"
    Quote = "Quote"
    Bulk = "Bulk"
    Universe = "Universe"
    OpenInterest = "OpenInterest"
    Open_Interest = "Open Interest"

    @classmethod
    def get_all_members(cls):
        """
        Retrieve all members (values) of the QCDataType enumeration.

        Returns:
        list: A list containing all the values of the QCDataType enumeration.

        Example:
        >>> all_data_types = QCDataType.get_all_members()
        >>> print(all_data_types)
        ['Trade', 'Quote', 'OpenInterest']
        """
        return list(cls.__members__.values())

    @classmethod
    def get_all_members_except(cls, skip_value:str):
        return [value for value in QCDataType.__members__.values() if value != skip_value]

class QCSecurityType(str, Enum):
    Equity = "Equity"
    Index = "Index"
    Forex = "Forex"
    CFD = "Cfd"
    Future = "Future"
    Crypto = "Crypto"
    CryptoFuture = "CryptoFuture"
    Option = "Option"
    IndexOption = "IndexOption"
    Commodity = "Commodity"
    FutureOption = "FutureOption"

    @classmethod
    def get_all_members(cls):
        """
        Retrieve all members (values) of the QCSecurityType enumeration.

        Returns:
        list: A list containing all the values of the QCSecurityType enumeration.

        Example:
        >>> all_security_types = QCSecurityType.get_all_members()
        >>> print(all_security_types)
        ['Equity', 'Index', 'Forex', 'Cfd', 'Future', 'Crypto', 'CryptoFuture', 'Option', 'IndexOption', 'Commodity', 'FutureOption']
        """
        return list(cls.__members__.values())


class QCResolution(str, Enum):
    Tick = "Tick"
    Second = "Second"
    Minute = "Minute"
    Hour = "Hour"
    Daily = "Daily"

    @classmethod
    def by_name(cls, name: str) -> 'QCResolution':
        """Returns the enum member with the same name as the given one, case insensitively.

        :param name: the name of the enum member (case insensitive)
        :return: the matching enum member
        """
        for k, v in cls.__members__.items():
            if k.lower() == name.lower():
                return v
        raise ValueError(f"QCResolution has no member named '{name}'")

    @classmethod
    def get_all_members(cls):
        """
        Retrieve all members (values) of the QCResolution enumeration.

        Returns:
        list: A list containing all the values of the QCResolution enumeration.

        Example:
        >>> all_resolutions = QCResolution.get_all_members()
        >>> print(all_resolutions)
        ['Tick', 'Second', 'Minute', 'Hour', 'Daily']
        """
        return list(cls.__members__.values())
