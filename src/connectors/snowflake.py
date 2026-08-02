"""Snowflake connector for CDP application."""

import snowflake.connector
from snowflake.connector import DictCursor
from typing import List, Dict, Any, Optional, Generator
from contextlib import contextmanager
import structlog

from src.config.settings import settings

logger = structlog.get_logger(__name__)


class SnowflakeConnector:
    """Connector for Snowflake data warehouse."""

    def __init__(self, config: Optional[Dict[str, str]] = None):
        """Initialize Snowflake connector.

        Args:
            config: Optional Snowflake configuration. If not provided, uses app settings.
        """
        self.config = config or settings.get_snowflake_config()
        self._connection = None

    @contextmanager
    def get_connection(self):
        """Context manager for Snowflake connections."""
        conn = None
        try:
            conn = snowflake.connector.connect(
                account=self.config["account"],
                user=self.config["user"],
                password=self.config["password"],
                database=self.config["database"],
                schema=self.config["schema"],
                warehouse=self.config["warehouse"],
                cursor_class=DictCursor,
            )
            yield conn
        except Exception as e:
            logger.error("Snowflake connection error", error=str(e))
            raise
        finally:
            if conn:
                conn.close()

    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Execute a SQL query and return results.

        Args:
            query: SQL query to execute
            params: Optional query parameters

        Returns:
            List of dictionaries containing query results
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                results = []
                for row in cursor.fetchall():
                    results.append(dict(zip(columns, row)))
                logger.info("Query executed successfully", rows_returned=len(results))
                return results
            except Exception as e:
                logger.error("Query execution failed", error=str(e), query=query)
                raise
            finally:
                cursor.close()

    def fetch_segment_data(
        self,
        table_name: str,
        query: str,
        limit: Optional[int] = None,
    ) -> Generator[List[Dict[str, Any]], None, None]:
        """Fetch data for a segment in batches.

        Args:
            table_name: Name of the Snowflake table
            query: SQL query to fetch segment data
            limit: Optional limit on number of records

        Yields:
            Batches of customer profile data
        """
        batch_size = 1000
        offset = 0

        while True:
            paginated_query = f"{query} LIMIT {batch_size} OFFSET {offset}"
            if limit and offset >= limit:
                break

            results = self.execute_query(paginated_query)
            if not results:
                break

            yield results
            offset += batch_size

            logger.info("Fetched batch", table=table_name, batch_size=len(results), offset=offset)

    def test_connection(self) -> bool:
        """Test Snowflake connection.

        Returns:
            True if connection is successful
        """
        try:
            result = self.execute_query("SELECT CURRENT_TIMESTAMP()")
            logger.info("Snowflake connection test successful", result=result)
            return True
        except Exception as e:
            logger.error("Snowflake connection test failed", error=str(e))
            return False

    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table.

        Args:
            table_name: Name of the table

        Returns:
            List of column information
        """
        query = f"""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
        """
        return self.execute_query(query, {"TABLE_SCHEMA": self.config["schema"], "TABLE_NAME": table_name})

    def validate_query(self, query: str) -> Dict[str, Any]:
        """Validate a SQL query without executing it fully.

        Args:
            query: SQL query to validate

        Returns:
            Validation result with success status and any errors
        """
        try:
            # Use EXPLAIN to validate query without full execution
            explain_query = f"EXPLAIN {query}"
            self.execute_query(explain_query)
            return {"valid": True, "error": None}
        except Exception as e:
            return {"valid": False, "error": str(e)}
