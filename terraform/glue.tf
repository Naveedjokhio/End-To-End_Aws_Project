# Glue Data Catalog database — yahan crawlers apni tables banayenge
resource "aws_glue_catalog_database" "cricket_raw_db" {
  name = "cricket_raw_db"
}

resource "aws_glue_catalog_database" "cricket_processed_db" {
  name = "cricket_processed_db"
}

# IAM role jo Glue crawlers/jobs use karenge
resource "aws_iam_role" "glue_role" {
  name = "${var.project_name}-glue-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "glue.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "glue_service_role" {
  role       = aws_iam_role.glue_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_iam_role_policy" "glue_s3_access" {
  name = "${var.project_name}-glue-s3-access"
  role = aws_iam_role.glue_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:DeleteObject"]
        Resource = [
          aws_s3_bucket.raw_data.arn,
          "${aws_s3_bucket.raw_data.arn}/*"
        ]
      }
    ]
  })
}

# Crawler: raw/batch/matches
resource "aws_glue_crawler" "matches_crawler" {
  name          = "${var.project_name}-matches-crawler"
  role          = aws_iam_role.glue_role.arn
  database_name = aws_glue_catalog_database.cricket_raw_db.name

  s3_target {
    path = "s3://${aws_s3_bucket.raw_data.bucket}/raw/batch/matches/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }
}

# Crawler: raw/batch/series
resource "aws_glue_crawler" "series_crawler" {
  name          = "${var.project_name}-series-crawler"
  role          = aws_iam_role.glue_role.arn
  database_name = aws_glue_catalog_database.cricket_raw_db.name

  s3_target {
    path = "s3://${aws_s3_bucket.raw_data.bucket}/raw/batch/series/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }
}

# Crawler: raw/streaming/scorecards (live match data)
resource "aws_glue_crawler" "scorecards_crawler" {
  name          = "${var.project_name}-scorecards-crawler"
  role          = aws_iam_role.glue_role.arn
  database_name = aws_glue_catalog_database.cricket_raw_db.name

  s3_target {
    path = "s3://${aws_s3_bucket.raw_data.bucket}/raw/streaming/scorecards/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }
}

# Crawler: processed/ (Parquet output ke baad tables banane k liye)
resource "aws_glue_crawler" "processed_crawler" {
  name          = "${var.project_name}-processed-crawler"
  role          = aws_iam_role.glue_role.arn
  database_name = aws_glue_catalog_database.cricket_processed_db.name

  s3_target {
    path = "s3://${aws_s3_bucket.raw_data.bucket}/processed/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }
}