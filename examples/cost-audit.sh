#!/bin/bash
# Cost optimization audit script

echo "=== AWS Cost Analysis ==="

# Check unused resources
echo "Unused EBS volumes:"
aws ec2 describe-volumes --filters Name=status,Values=available --query 'Volumes[*].[VolumeId,Size,CreateTime]'

# Check for idle instances
echo "Stopped instances (may incur costs):"
aws ec2 describe-instances --filters Name=instance-state-name,Values=stopped --query 'Reservations[*].Instances[*].[InstanceId,Tags[?Key==`Name`].Value|[0]]'

# Analyze RDS usage
echo "Underutilized RDS instances:"
aws rds describe-db-instances --query 'DBInstances[*].[DBInstanceIdentifier,DBInstanceClass,EngineVersion]'

# Calculate current spend
echo "Monthly spend estimate:"
aws ce get-cost-and-usage --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity DAILY --metrics "UnblendedCost" --group-by Type=DIMENSION,Key=SERVICE
