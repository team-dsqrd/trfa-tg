# CLAUDE_DATA.md - Data Engineering & Pipelines Guide

## Purpose
Guidelines for data engineering, ETL/ELT pipelines, data quality, and data warehouse design.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_BACKEND.md` (for database context)

---

## Table of Contents
1. [Data Pipeline Architecture](#data-pipeline-architecture)
2. [ETL vs ELT](#etl-vs-elt)
3. [Data Quality & Validation](#data-quality--validation)
4. [Batch Processing](#batch-processing)
5. [Stream Processing](#stream-processing)
6. [Data Warehouse Design](#data-warehouse-design)
7. [Data Governance](#data-governance)

---

## Data Pipeline Architecture

### Modern Data Stack
```yaml
data_stack:
  ingestion:
    batch: [Airbyte, Fivetran, Stitch]
    streaming: [Kafka, Pulsar, Kinesis]
    custom: [Python scripts, Apache NiFi]
  
  storage:
    data_lake: [S3, Azure Data Lake, GCS]
    data_warehouse: [Snowflake, BigQuery, Redshift]
    data_lakehouse: [Databricks, Delta Lake]
  
  transformation:
    sql_based: [dbt, Dataform]
    code_based: [Apache Spark, Pandas, Polars]
  
  orchestration:
    workflow: [Airflow, Prefect, Dagster, Temporal]
    scheduling: [Cron, AWS Step Functions]
  
  quality:
    validation: [Great Expectations, Soda, dbt tests]
    monitoring: [Monte Carlo, Datadog, custom]
```

### Pipeline Design Patterns
```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, List, Optional
from datetime import datetime

@dataclass
class PipelineContext:
    """Context passed through pipeline stages"""
    run_id: str
    start_time: datetime
    params: dict
    metadata: dict = None

class PipelineStage(ABC):
    """Base class for pipeline stages"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    def execute(self, data: Any, context: PipelineContext) -> Any:
        """Execute the stage"""
        pass
    
    def validate_input(self, data: Any) -> bool:
        """Validate input data"""
        return data is not None
    
    def handle_error(self, error: Exception, context: PipelineContext):
        """Handle errors"""
        print(f"Error in {self.name}: {str(error)}")
        raise

class Pipeline:
    """Data pipeline orchestrator"""
    
    def __init__(self, name: str, stages: List[PipelineStage]):
        self.name = name
        self.stages = stages
    
    def run(self, initial_data: Any, params: dict = None) -> Any:
        context = PipelineContext(
            run_id=str(uuid.uuid4()),
            start_time=datetime.now(),
            params=params or {},
            metadata={}
        )
        
        data = initial_data
        
        for stage in self.stages:
            try:
                print(f"Running stage: {stage.name}")
                
                if not stage.validate_input(data):
                    raise ValueError(f"Invalid input for stage {stage.name}")
                
                data = stage.execute(data, context)
                
                print(f"Stage {stage.name} completed")
                
            except Exception as e:
                stage.handle_error(e, context)
        
        return data

# Example stages
class ExtractStage(PipelineStage):
    def __init__(self, source: str):
        super().__init__(f"Extract from {source}")
        self.source = source
    
    def execute(self, data: Any, context: PipelineContext) -> pd.DataFrame:
        # Extract data from source
        df = pd.read_csv(self.source)
        context.metadata['rows_extracted'] = len(df)
        return df

class TransformStage(PipelineStage):
    def __init__(self, transformations: List[callable]):
        super().__init__("Transform")
        self.transformations = transformations
    
    def execute(self, data: pd.DataFrame, context: PipelineContext) -> pd.DataFrame:
        df = data.copy()
        
        for transform in self.transformations:
            df = transform(df)
        
        context.metadata['rows_after_transform'] = len(df)
        return df

class LoadStage(PipelineStage):
    def __init__(self, destination: str):
        super().__init__(f"Load to {destination}")
        self.destination = destination
    
    def execute(self, data: pd.DataFrame, context: PipelineContext) -> None:
        data.to_csv(self.destination, index=False)
        context.metadata['rows_loaded'] = len(data)
        return context

# Usage
pipeline = Pipeline(
    name="user-data-pipeline",
    stages=[
        ExtractStage("data/raw/users.csv"),
        TransformStage([
            lambda df: df.dropna(),
            lambda df: df[df['age'] >= 18],
            lambda df: df.drop_duplicates()
        ]),
        LoadStage("data/processed/users_clean.csv")
    ]
)

result = pipeline.run(None)
```

---

## ETL vs ELT

### ETL (Extract, Transform, Load)
```python
class ETLPipeline:
    """Traditional ETL - transform before loading"""
    
    def __init__(self, source, destination):
        self.source = source
        self.destination = destination
    
    def extract(self) -> pd.DataFrame:
        """Extract data from source"""
        print("Extracting data...")
        return pd.read_csv(self.source)
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform data (cleansing, aggregation)"""
        print("Transforming data...")
        
        # Data cleansing
        df = df.dropna()
        df = df.drop_duplicates()
        
        # Data transformation
        df['created_at'] = pd.to_datetime(df['created_at'])
        df['age_group'] = pd.cut(
            df['age'],
            bins=[0, 18, 35, 50, 100],
            labels=['<18', '18-35', '35-50', '50+']
        )
        
        # Aggregation
        df_agg = df.groupby(['age_group', 'country']).agg({
            'user_id': 'count',
            'revenue': 'sum'
        }).reset_index()
        
        return df_agg
    
    def load(self, df: pd.DataFrame):
        """Load transformed data to destination"""
        print("Loading data...")
        df.to_sql(
            'user_analytics',
            self.destination,
            if_exists='replace',
            index=False
        )
    
    def run(self):
        df = self.extract()
        df_transformed = self.transform(df)
        self.load(df_transformed)
        print("ETL pipeline completed")
```

### ELT (Extract, Load, Transform)
```sql
-- ELT - load raw data first, transform in warehouse

-- 1. Extract & Load (Python/Airflow)
-- Data is loaded as-is into staging tables

-- 2. Transform (SQL in warehouse)
-- staging.raw_users → analytics.users_clean
CREATE OR REPLACE TABLE analytics.users_clean AS
SELECT
    user_id,
    email,
    LOWER(TRIM(username)) AS username,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CASE
        WHEN age < 18 THEN '<18'
        WHEN age BETWEEN 18 AND 35 THEN '18-35'
        WHEN age BETWEEN 35 AND 50 THEN '35-50'
        ELSE '50+'
    END AS age_group,
    UPPER(country) AS country
FROM staging.raw_users
WHERE email IS NOT NULL
    AND username IS NOT NULL
    AND created_at IS NOT NULL;

-- 3. Aggregate (in warehouse)
CREATE OR REPLACE TABLE analytics.user_metrics AS
SELECT
    age_group,
    country,
    DATE_TRUNC('day', created_at) AS signup_date,
    COUNT(*) AS user_count,
    SUM(lifetime_value) AS total_revenue
FROM analytics.users_clean
GROUP BY 1, 2, 3;
```

---

## Data Quality & Validation

### Schema Validation
```python
import great_expectations as gx
from great_expectations.core.batch import RuntimeBatchRequest

# Initialize Great Expectations
context = gx.get_context()

# Create expectation suite
suite = context.create_expectation_suite(
    expectation_suite_name="user_data_suite",
    overwrite_existing=True
)

# Add expectations
suite.add_expectation(
    gx.core.ExpectationConfiguration(
        expectation_type="expect_table_columns_to_match_ordered_list",
        kwargs={
            "column_list": ["user_id", "email", "username", "age", "created_at"]
        }
    )
)

suite.add_expectation(
    gx.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "user_id"}
    )
)

suite.add_expectation(
    gx.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_unique",
        kwargs={"column": "user_id"}
    )
)

suite.add_expectation(
    gx.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_match_regex",
        kwargs={
            "column": "email",
            "regex": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        }
    )
)

suite.add_expectation(
    gx.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={
            "column": "age",
            "min_value": 0,
            "max_value": 120
        }
    )
)

# Validate data
batch_request = RuntimeBatchRequest(
    datasource_name="pandas_datasource",
    data_connector_name="default_runtime_data_connector",
    data_asset_name="user_data",
    runtime_parameters={"batch_data": df},
    batch_identifiers={"default_identifier_name": "default_identifier"}
)

checkpoint_config = {
    "name": "user_data_checkpoint",
    "config_version": 1.0,
    "class_name": "SimpleCheckpoint",
    "validations": [
        {
            "batch_request": batch_request,
            "expectation_suite_name": "user_data_suite"
        }
    ]
}

checkpoint = context.add_checkpoint(**checkpoint_config)
result = checkpoint.run()

if not result["success"]:
    raise ValueError("Data validation failed!")
```

### Data Quality Metrics
```python
class DataQualityChecker:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.metrics = {}
    
    def check_completeness(self):
        """Check for missing values"""
        total_cells = self.df.shape[0] * self.df.shape[1]
        missing_cells = self.df.isnull().sum().sum()
        completeness = (total_cells - missing_cells) / total_cells
        
        self.metrics['completeness'] = {
            'score': completeness,
            'missing_by_column': self.df.isnull().sum().to_dict()
        }
    
    def check_uniqueness(self, column: str):
        """Check for duplicates"""
        total = len(self.df)
        unique = self.df[column].nunique()
        uniqueness = unique / total
        
        self.metrics[f'uniqueness_{column}'] = {
            'score': uniqueness,
            'duplicates': total - unique
        }
    
    def check_validity(self, column: str, valid_values: set):
        """Check if values are in valid set"""
        invalid = ~self.df[column].isin(valid_values)
        validity = 1 - (invalid.sum() / len(self.df))
        
        self.metrics[f'validity_{column}'] = {
            'score': validity,
            'invalid_count': invalid.sum(),
            'invalid_values': self.df[invalid][column].unique().tolist()
        }
    
    def check_consistency(self, column1: str, column2: str, rule: callable):
        """Check business rule consistency"""
        violations = ~rule(self.df[column1], self.df[column2])
        consistency = 1 - (violations.sum() / len(self.df))
        
        self.metrics[f'consistency_{column1}_{column2}'] = {
            'score': consistency,
            'violations': violations.sum()
        }
    
    def generate_report(self) -> dict:
        """Generate comprehensive quality report"""
        return {
            'timestamp': datetime.now().isoformat(),
            'row_count': len(self.df),
            'column_count': len(self.df.columns),
            'metrics': self.metrics,
            'overall_score': sum(
                m['score'] for m in self.metrics.values() if 'score' in m
            ) / len(self.metrics)
        }

# Usage
checker = DataQualityChecker(df)
checker.check_completeness()
checker.check_uniqueness('user_id')
checker.check_validity('country', {'US', 'UK', 'CA', 'AU'})
checker.check_consistency(
    'start_date',
    'end_date',
    lambda start, end: start <= end
)

report = checker.generate_report()
print(f"Overall Data Quality Score: {report['overall_score']:.2%}")
```

---

## Batch Processing

### Apache Spark Pipeline
```python
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Initialize Spark
spark = SparkSession.builder \
    .appName("UserDataPipeline") \
    .config("spark.sql.adaptive.enabled", "true") \
    .getOrCreate()

class SparkETLPipeline:
    def __init__(self, spark: SparkSession):
        self.spark = spark
    
    def extract(self, path: str):
        """Read data from source"""
        return self.spark.read \
            .option("header", "true") \
            .option("inferSchema", "true") \
            .csv(path)
    
    def transform(self, df):
        """Apply transformations"""
        # Data cleansing
        df = df.dropna(subset=['user_id', 'email'])
        df = df.dropDuplicates(['user_id'])
        
        # Date transformations
        df = df.withColumn(
            'created_at',
            F.to_timestamp('created_at')
        )
        
        # Add calculated columns
        df = df.withColumn(
            'age_group',
            F.when(F.col('age') < 18, '<18')
             .when(F.col('age').between(18, 35), '18-35')
             .when(F.col('age').between(35, 50), '35-50')
             .otherwise('50+')
        )
        
        # Window functions
        window_spec = Window.partitionBy('country').orderBy(F.desc('revenue'))
        df = df.withColumn(
            'revenue_rank',
            F.row_number().over(window_spec)
        )
        
        # Aggregations
        df_agg = df.groupBy('age_group', 'country') \
            .agg(
                F.count('user_id').alias('user_count'),
                F.sum('revenue').alias('total_revenue'),
                F.avg('revenue').alias('avg_revenue'),
                F.percentile_approx('revenue', 0.5).alias('median_revenue')
            )
        
        return df_agg
    
    def load(self, df, path: str, mode: str = 'overwrite'):
        """Write data to destination"""
        df.write \
            .mode(mode) \
            .partitionBy('country') \
            .parquet(path)
    
    def run(self, source_path: str, dest_path: str):
        df = self.extract(source_path)
        df_transformed = self.transform(df)
        self.load(df_transformed, dest_path)
        
        # Print statistics
        print(f"Processed {df_transformed.count()} rows")

# Usage
pipeline = SparkETLPipeline(spark)
pipeline.run(
    source_path="s3://bucket/raw/users/*.csv",
    dest_path="s3://bucket/processed/users/"
)
```

---

## Stream Processing

### Apache Kafka + Spark Streaming
```python
from pyspark.sql.streaming import StreamingQuery
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

# Define schema
schema = StructType([
    StructField("user_id", StringType(), False),
    StructField("event_type", StringType(), False),
    StructField("timestamp", StringType(), False),
    StructField("properties", StringType(), True)
])

# Read from Kafka
df_stream = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "localhost:9092") \
    .option("subscribe", "user-events") \
    .option("startingOffsets", "latest") \
    .load()

# Parse JSON and apply schema
df_parsed = df_stream.selectExpr("CAST(value AS STRING) as json") \
    .select(F.from_json(F.col("json"), schema).alias("data")) \
    .select("data.*")

# Transformations
df_transformed = df_parsed \
    .withColumn("event_hour", F.date_trunc("hour", F.col("timestamp"))) \
    .withColumn("event_date", F.to_date(F.col("timestamp")))

# Windowed aggregations
df_windowed = df_transformed \
    .withWatermark("timestamp", "10 minutes") \
    .groupBy(
        F.window("timestamp", "5 minutes", "1 minute"),
        "event_type"
    ) \
    .agg(
        F.count("*").alias("event_count"),
        F.countDistinct("user_id").alias("unique_users")
    )

# Write to sink
query = df_windowed.writeStream \
    .outputMode("append") \
    .format("parquet") \
    .option("path", "s3://bucket/streaming/events/") \
    .option("checkpointLocation", "s3://bucket/checkpoints/events/") \
    .trigger(processingTime="1 minute") \
    .start()

query.awaitTermination()
```

---

## Data Warehouse Design

### Star Schema Design
```sql
-- Dimension Tables
CREATE TABLE dim_users (
    user_key BIGINT PRIMARY KEY,
    user_id VARCHAR(50) UNIQUE NOT NULL,
    username VARCHAR(100),
    email VARCHAR(255),
    signup_date DATE,
    country VARCHAR(2),
    age_group VARCHAR(20),
    -- SCD Type 2 fields
    effective_date DATE NOT NULL,
    expiration_date DATE,
    is_current BOOLEAN DEFAULT TRUE,
    version INTEGER DEFAULT 1
);

CREATE TABLE dim_products (
    product_key BIGINT PRIMARY KEY,
    product_id VARCHAR(50) UNIQUE NOT NULL,
    product_name VARCHAR(255),
    category VARCHAR(100),
    subcategory VARCHAR(100),
    unit_price DECIMAL(10,2),
    -- Metadata
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    day_of_week INTEGER,
    day_name VARCHAR(10),
    day_of_month INTEGER,
    day_of_year INTEGER,
    week_of_year INTEGER,
    month INTEGER,
    month_name VARCHAR(10),
    quarter INTEGER,
    year INTEGER,
    is_weekend BOOLEAN,
    is_holiday BOOLEAN
);

-- Fact Table
CREATE TABLE fact_orders (
    order_key BIGINT PRIMARY KEY,
    order_id VARCHAR(50) UNIQUE NOT NULL,
    user_key BIGINT REFERENCES dim_users(user_key),
    product_key BIGINT REFERENCES dim_products(product_key),
    date_key INTEGER REFERENCES dim_date(date_key),
    -- Measures
    quantity INTEGER,
    unit_price DECIMAL(10,2),
    discount_amount DECIMAL(10,2),
    tax_amount DECIMAL(10,2),
    total_amount DECIMAL(10,2),
    -- Degenerate dimensions
    order_status VARCHAR(20),
    payment_method VARCHAR(50),
    -- Audit
    created_at TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_fact_orders_user ON fact_orders(user_key);
CREATE INDEX idx_fact_orders_product ON fact_orders(product_key);
CREATE INDEX idx_fact_orders_date ON fact_orders(date_key);
CREATE INDEX idx_fact_orders_status ON fact_orders(order_status);
```

### Slowly Changing Dimensions (SCD Type 2)
```sql
-- Procedure to update SCD Type 2
CREATE OR REPLACE PROCEDURE update_user_dimension(
    p_user_id VARCHAR,
    p_username VARCHAR,
    p_email VARCHAR,
    p_country VARCHAR,
    p_age_group VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_current_record RECORD;
    v_new_key BIGINT;
BEGIN
    -- Get current record
    SELECT * INTO v_current_record
    FROM dim_users
    WHERE user_id = p_user_id
      AND is_current = TRUE;
    
    -- Check if attributes changed
    IF v_current_record IS NULL THEN
        -- New user - insert
        INSERT INTO dim_users (
            user_key, user_id, username, email, country, age_group,
            effective_date, expiration_date, is_current, version
        )
        VALUES (
            nextval('dim_users_key_seq'), p_user_id, p_username,
            p_email, p_country, p_age_group,
            CURRENT_DATE, NULL, TRUE, 1
        );
    ELSIF v_current_record.username != p_username
       OR v_current_record.email != p_email
       OR v_current_record.country != p_country
       OR v_current_record.age_group != p_age_group THEN
        -- Attributes changed - expire current and insert new
        
        -- Expire current record
        UPDATE dim_users
        SET expiration_date = CURRENT_DATE - 1,
            is_current = FALSE
        WHERE user_key = v_current_record.user_key;
        
        -- Insert new version
        INSERT INTO dim_users (
            user_key, user_id, username, email, country, age_group,
            effective_date, expiration_date, is_current, version
        )
        VALUES (
            nextval('dim_users_key_seq'), p_user_id, p_username,
            p_email, p_country, p_age_group,
            CURRENT_DATE, NULL, TRUE, v_current_record.version + 1
        );
    END IF;
END;
$$;
```

---

## Data Governance

### Data Lineage Tracking
```python
class DataLineageTracker:
    def __init__(self):
        self.lineage_graph = {}
    
    def track_transformation(
        self,
        source: str,
        destination: str,
        transformation: str,
        metadata: dict = None
    ):
        """Track data lineage"""
        if destination not in self.lineage_graph:
            self.lineage_graph[destination] = []
        
        self.lineage_graph[destination].append({
            'source': source,
            'transformation': transformation,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata or {}
        })
    
    def get_lineage(self, table: str, depth: int = 1):
        """Get upstream lineage"""
        if depth == 0 or table not in self.lineage_graph:
            return {}
        
        lineage = {
            'table': table,
            'sources': []
        }
        
        for entry in self.lineage_graph[table]:
            source_lineage = self.get_lineage(entry['source'], depth - 1)
            lineage['sources'].append({
                **entry,
                'upstream': source_lineage
            })
        
        return lineage

# Usage
tracker = DataLineageTracker()
tracker.track_transformation(
    source='raw.users',
    destination='staging.users_clean',
    transformation='data_cleansing',
    metadata={'rows_filtered': 1000}
)
tracker.track_transformation(
    source='staging.users_clean',
    destination='analytics.user_metrics',
    transformation='aggregation',
    metadata={'aggregation_level': 'daily'}
)

lineage = tracker.get_lineage('analytics.user_metrics', depth=2)
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_BACKEND.md, CLAUDE_ML.md, CLAUDE_DEVOPS.md

