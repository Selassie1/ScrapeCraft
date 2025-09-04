"""
Extraction endpoint for managing data extraction and export
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import List
from datetime import datetime

from app.core.database import get_db
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/{job_id}/schema")
async def get_job_schema(
    job_id: str,
    db=Depends(get_db)
):
    """Get detected fields schema for a job"""
    
    # Check if job exists
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # TODO: Implement actual schema detection
    # For now, return a mock schema
    mock_schema = [
        "name", "email", "phone", "address", 
        "city", "postal_code", "page_url", "contact_url"
    ]
    
    return {"fields": mock_schema}


@router.get("/{job_id}/preview")
async def get_job_preview(
    job_id: str,
    limit: int = 10,
    db=Depends(get_db)
):
    """Get preview of extracted data for a job"""
    
    # Check if job exists
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get rows for the job
    rows = db.get_job_rows(job_id, limit=limit)
    
    # TODO: Parse JSON blob and return actual data
    # For now, return mock data if rows exist
    mock_rows = [
        {
            "id": row["id"],
            "name": "Sample Name",
            "email": "sample@example.com",
            "phone": "+1234567890",
            "page_url": row["source_url"]
        }
        for row in rows
    ]
    
    return {
        "rows": mock_rows,
        "total_rows": len(rows),
        "has_more": len(rows) >= limit
    }


@router.get("/{job_id}/rows")
async def get_job_rows(
    job_id: str,
    limit: int = 100,
    offset: int = 0,
    db=Depends(get_db)
):
    """Get extracted data rows for a job"""
    
    # Check if job exists
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get rows for the job
    rows = db.get_job_rows(job_id, limit=limit, offset=offset)
    
    logger.info(f"Retrieved {len(rows)} rows for job {job_id}")
    
    return rows


@router.get("/{job_id}/export")
async def export_job_data(
    job_id: str,
    format: str = "csv",
    db=Depends(get_db)
):
    """Export job data to CSV or JSON"""
    
    # Check if job exists
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get all rows for the job
    rows = db.get_job_rows(job_id, limit=10000)  # Get all rows
    
    if not rows:
        raise HTTPException(status_code=404, detail="No data found for export")
    
    logger.info(f"Export requested for job {job_id} in {format} format with {len(rows)} rows")
    
    if format.lower() == "csv":
        # Generate CSV content
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(["Source URL", "Page Title", "Emails", "Phones", "Addresses", "Social Links", "Extracted At"])
        
        # Write data rows - create separate rows for each email/phone combination
        for row in rows:
            extracted_data = row.get("extracted_data", {})
            
            # Extract emails and phones
            emails = []
            if extracted_data.get("email"):
                emails.append(extracted_data["email"])
            if extracted_data.get("emails"):
                emails.extend(extracted_data["emails"])
            
            phones = []
            if extracted_data.get("phone"):
                phones.append(extracted_data["phone"])
            if extracted_data.get("phones"):
                phones.extend(extracted_data["phones"])
            
            # Remove duplicates
            emails = list(set(emails))
            phones = list(set(phones))
            
            # If we have both emails and phones, create rows for each combination
            if emails and phones:
                for email in emails:
                    for phone in phones:
                        writer.writerow([
                            row.get("source_url", ""),
                            extracted_data.get("title", ""),
                            email,
                            phone,
                            "; ".join(extracted_data.get("addresses", [])),
                            "; ".join(extracted_data.get("social_links", [])),
                            extracted_data.get("extracted_at", "")
                        ])
            # If we only have emails, create one row per email
            elif emails:
                for email in emails:
                    writer.writerow([
                        row.get("source_url", ""),
                        extracted_data.get("title", ""),
                        email,
                        "",  # No phone
                        "; ".join(extracted_data.get("addresses", [])),
                        "; ".join(extracted_data.get("social_links", [])),
                        extracted_data.get("extracted_at", "")
                    ])
            # If we only have phones, create one row per phone
            elif phones:
                for phone in phones:
                    writer.writerow([
                        row.get("source_url", ""),
                        extracted_data.get("title", ""),
                        "",  # No email
                        phone,
                        "; ".join(extracted_data.get("addresses", [])),
                        "; ".join(extracted_data.get("social_links", [])),
                        extracted_data.get("extracted_at", "")
                    ])
            # If we have neither, still create one row
            else:
                writer.writerow([
                    row.get("source_url", ""),
                    extracted_data.get("title", ""),
                    "",  # No email
                    "",  # No phone
                    "; ".join(extracted_data.get("addresses", [])),
                    "; ".join(extracted_data.get("social_links", [])),
                    extracted_data.get("extracted_at", "")
                ])
        
        csv_content = output.getvalue()
        output.close()
        
        from fastapi.responses import Response
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=scrapecraft-job-{job_id}.csv"}
        )
    
    elif format.lower() == "json":
        # Generate JSON content
        import json
        
        export_data = {
            "job_id": job_id,
            "job_url": job.get("url", ""),
            "exported_at": datetime.now().isoformat(),
            "total_records": len(rows),
            "data": []
        }
        
        for row in rows:
            export_data["data"].append({
                "source_url": row.get("source_url", ""),
                "extracted_data": row.get("extracted_data", {}),
                "created_at": row.get("created_at", "")
            })
        
        json_content = json.dumps(export_data, indent=2)
        
        from fastapi.responses import Response
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=scrapecraft-job-{job_id}.json"}
        )
    
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'csv' or 'json'")