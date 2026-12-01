"""Fixture preconditions: mysql_app.py:5-7 and mysql_app.py:11-23."""

import importlib
import io
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, call


class ConnectorError(Exception):
    pass


mysql_package = types.ModuleType("mysql")
mysql_package.__path__ = []
mysql_connector = types.ModuleType("mysql.connector")
mysql_connector.Error = ConnectorError
mysql_connector.connect = Mock()
mysql_package.connector = mysql_connector
sys.modules["mysql"] = mysql_package
sys.modules["mysql.connector"] = mysql_connector

mysql_app = importlib.import_module("mysql_app")


class TestCreateServerConnection(unittest.TestCase):
    def setUp(self):
        mysql_connector.connect.reset_mock()
        mysql_connector.connect.side_effect = None
        mysql_connector.connect.return_value = None

    def call_connection(self, inputs):
        output = io.StringIO()
        with redirect_stdout(output):
            connection = mysql_app.create_server_connection(*inputs)
        return connection, output.getvalue()

    def test_smallest_source_configured_input_forwards_arguments(self):
        inputs = ("localhost", "root", "")
        connection = object()
        mysql_connector.connect.return_value = connection

        actual, output = self.call_connection(inputs)

        self.assertIs(actual, connection)
        self.assertEqual(
            output,
            "Connection to MySQL DB successful\n",
            f"input={inputs!r}; expected success message; actual={output!r}",
        )
        mysql_connector.connect.assert_called_once_with(
            host="localhost",
            user="root",
            passwd="",
        )
        self.assertEqual(inputs, ("localhost", "root", ""))

    def test_ordinary_input_forwards_arguments_and_returns_connection(self):
        inputs = ("db.example.test", "sample_user", "sample_password")
        connection = object()
        mysql_connector.connect.return_value = connection

        actual, output = self.call_connection(inputs)

        self.assertIs(actual, connection)
        self.assertEqual(output, "Connection to MySQL DB successful\n")
        mysql_connector.connect.assert_called_once_with(
            host="db.example.test",
            user="sample_user",
            passwd="sample_password",
        )

    def test_repeatability_after_another_input(self):
        first_input = ("localhost", "root", "")
        other_input = ("db.example.test", "sample_user", "sample_password")
        first_connection = object()
        other_connection = object()
        mysql_connector.connect.side_effect = [
            first_connection,
            other_connection,
            first_connection,
        ]

        first_result, first_output = self.call_connection(first_input)
        other_result, other_output = self.call_connection(other_input)
        repeated_result, repeated_output = self.call_connection(first_input)

        self.assertIs(first_result, first_connection)
        self.assertIs(other_result, other_connection)
        self.assertIs(repeated_result, first_connection)
        self.assertEqual(
            (first_output, other_output, repeated_output),
            (
                "Connection to MySQL DB successful\n",
                "Connection to MySQL DB successful\n",
                "Connection to MySQL DB successful\n",
            ),
        )
        self.assertEqual(
            mysql_connector.connect.call_args_list,
            [
                call(host="localhost", user="root", passwd=""),
                call(
                    host="db.example.test",
                    user="sample_user",
                    passwd="sample_password",
                ),
                call(host="localhost", user="root", passwd=""),
            ],
        )

    def test_connector_error_returns_none_and_reports_failure(self):
        mysql_connector.connect.side_effect = ConnectorError("offline")
        inputs = ("localhost", "root", "")

        actual, output = self.call_connection(inputs)

        self.assertIsNone(actual)
        self.assertEqual(
            output,
            "The error 'offline' occurred\n",
            f"expected error output; actual={output!r}",
        )


if __name__ == "__main__":
    unittest.main()
