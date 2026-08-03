variable "aws_region" {
  description = "AWS region jahan resources banenge"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project ka naam, resource naming k liye prefix"
  type        = string
  default     = "cricket-pipeline"
}

variable "cricket_api_key" {
  description = "CricketData.org API key"
  type        = string
  sensitive   = true
}

variable "cricket_api_base_url" {
  description = "Cricket API ka base URL"
  type        = string
  default     = "https://api.cricketdata.org/v1"
}

variable "s3_bucket_name" {
  description = "Raw data store karne wala S3 bucket (globally unique naam do)"
  type        = string
}
