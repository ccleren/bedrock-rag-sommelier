output "state_bucket_name" {
  description = "Bucket S3 del estado remoto."
  value       = aws_s3_bucket.state.bucket
}

output "region" {
  description = "Región del bucket de estado."
  value       = var.region
}

output "backend_hcl" {
  description = "Contenido para infra/environments/dev/backend.hcl."
  value       = <<-EOT
    bucket = "${aws_s3_bucket.state.bucket}"
    region = "${var.region}"
  EOT
}
