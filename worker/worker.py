"""V1.5 batch index worker. Run as a Cloud Run Job, cron, or manually --once.

Requires 001_v15_review_only.sql and server-side secrets. The worker never
changes existing V1.4 chunk rows; it activates a new index only after completion.
"""
from __future__ import annotations
import argparse
import os
import pathlib
import tempfile
import time
import math
import logging
from datetime import datetime, timezone, timedelta
from typing import Any

import requests
from supabase import create_client

URL = os.environ.get("SUPABASE_URL", "")
SERVICE_KEY = os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
SILICONFLOW_KEY = os.environ.get("SILICONFLOW_API_KEY", "")
if not URL.startswith("https://") or not SERVICE_KEY or not SILICONFLOW_KEY:
    raise RuntimeError("Worker configuration missing: SUPABASE_URL, service key, or SILICONFLOW_API_KEY")
EXPECTED_PROJECT = os.getenv("EXPECTED_SUPABASE_PROJECT_REF", "").strip()
if EXPECTED_PROJECT and URL.split("//",1)[1].split(".",1)[0] != EXPECTED_PROJECT:
    raise RuntimeError("Refusing to index: SUPABASE_URL does not match expected project")
STALE_AFTER_MINUTES = max(60, int(os.getenv("STALE_AFTER_MINUTES", "120")))
MAX_ATTEMPTS = max(1,min(5,int(os.getenv("MAX_ATTEMPTS", "3"))))
client = create_client(URL, SERVICE_KEY)
BUCKET = "llb-private-kb"
EMBED_MODEL = "BAAI/bge-m3"


def text_chunks(text: str, limit: int = 700, overlap: int = 80):
    """Fallback ONLY for plain TXT/MD; retains newline boundaries."""
    blocks, heading = [], "正文"
    for paragraph in text.replace("\r\n", "\n").split("\n"):
        if paragraph.lstrip().startswith("# "):
            heading = paragraph.lstrip("# ").strip() or heading
        if paragraph.strip():
            blocks.append((heading, paragraph.strip()))
    out, buf, current = [], "", "正文"
    for head, paragraph in blocks:
        if len(buf) + len(paragraph) > limit or (head != current and buf):
            if buf.strip(): out.append({"text":buf.strip(),"section":current,"page_no":None,"source_locator":{"type":"text"}})
            buf = buf[-overlap:] if head == current else ""
        current = head
        buf += ("\n" if buf else "") + paragraph
        while len(buf) > limit:
            out.append({"text":buf[:limit],"section":current,"page_no":None,"source_locator":{"type":"text"}})
            buf = buf[max(1, limit-overlap):]
    if buf.strip(): out.append({"text":buf.strip(),"section":current,"page_no":None,"source_locator":{"type":"text"}})
    return out


def docling_chunks(path: pathlib.Path):
    from docling.document_converter import DocumentConverter
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
    from transformers import AutoTokenizer

    converter = DocumentConverter()
    result = converter.convert(str(path))
    # Same tokenizer family as BGE-M3; small chunks keep tables and headings retrievable.
    tokenizer = HuggingFaceTokenizer(tokenizer=AutoTokenizer.from_pretrained("BAAI/bge-m3"), max_tokens=500)
    splitter = HybridChunker(tokenizer=tokenizer, merge_peers=True)
    result_chunks=[]
    for chunk in splitter.chunk(result.document):
        text = splitter.contextualize(chunk).strip()
        if not text: continue
        headings = list(getattr(chunk.meta, "headings", None) or [])
        page = None
        try:
            for item in getattr(chunk.meta,"doc_items",[]) or []:
                prov = getattr(item,"prov",None) or []
                if prov:
                    page = getattr(prov[0],"page_no",None)
                    break
        except Exception:
            pass
        result_chunks.append({"text":text,"section":" / ".join(headings)[-180:] if headings else "正文","page_no":page,"source_locator":{"type":"docling","headings":headings[:8],"page":page}})
    if not result_chunks: raise ValueError("Docling did not extract searchable text")
    return result_chunks


def embed_batch(texts: list[str]):
    response = None
    for attempt in range(3):
        try:
            response = requests.post("https://api.siliconflow.cn/v1/embeddings",
                headers={"Authorization":f"Bearer {SILICONFLOW_KEY}"},
                json={"model":EMBED_MODEL,"input":texts}, timeout=90)
            if response.status_code not in (429,500,502,503,504):
                response.raise_for_status()
                break
            if attempt == 2:
                response.raise_for_status()
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2: raise
        time.sleep(2**attempt)
    if response is None or not response.ok:
        raise RuntimeError("Embedding provider unavailable")
    data = response.json().get("data", [])
    vectors = [None] * len(texts)
    for item in data:
        index, vec = item.get("index"), item.get("embedding")
        if not isinstance(index,int) or not 0<=index<len(texts) or not isinstance(vec,list) or len(vec)!=1024 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in vec):
            raise ValueError("Embedding dimension or numeric integrity check failed")
        vectors[index]=vec
    if any(v is None for v in vectors): raise ValueError("Missing embedding vectors")
    return vectors


def update_job(job_id: str, **fields):
    client.table("kb_index_jobs").update({**fields,"updated_at":datetime.now(timezone.utc).isoformat()}).eq("id",job_id).execute()


def process_one(job: dict[str,Any]):
    job_id,doc_id,uid=job['id'],job['document_id'],job['user_id']
    rows=client.table("kb_documents").select("id,user_id,filename,ext,status,storage_path,active_index_id").eq("id",doc_id).eq("user_id",uid).limit(1).execute().data or []
    if not rows: raise ValueError("Document no longer exists or ownership mismatch")
    d=rows[0]
    if d['status'] not in ('ready','indexing'): raise ValueError("Document was not parsed yet")
    # A crash after activation but before job completion should be recoverable without reprocessing.
    if d.get('active_index_id') == job_id:
        update_job(job_id,status='completed',completed_at=datetime.now(timezone.utc).isoformat(),error_code=None)
        print(f"job already activated doc={doc_id}")
        return
    if not d['storage_path'].startswith(uid+'/'): raise ValueError("Invalid storage ownership prefix")
    raw=client.storage.from_(BUCKET).download(d['storage_path'])
    if not raw: raise ValueError("Object not found")
    suffix='.'+str(d['ext']).lower()
    with tempfile.TemporaryDirectory(prefix='llb_v15_') as tmp:
        path=pathlib.Path(tmp)/('document'+suffix)
        path.write_bytes(raw)
        if suffix in ('.md','.txt'):
            chunks=text_chunks(path.read_text('utf-8'))
        else:
            chunks=docling_chunks(path)
    if not chunks: raise ValueError("No searchable content")
    if len(chunks)>1500: raise ValueError("Too many chunks; split source document")
    # Resumable upserts with stable (index_id, ordinal); previous rows are NOT activated until complete.
    update_job(job_id,total_chunks=len(chunks),processed_chunks=0)
    for first in range(0,len(chunks),12):
        batch=chunks[first:first+12]
        vectors=embed_batch([x['text'][:6000] for x in batch])
        objects=[]
        for i,(chunk,vec) in enumerate(zip(batch,vectors)):
            objects.append({"user_id":uid,"document_id":doc_id,"index_id":job_id,"ordinal":first+i,
                "section":chunk['section'],"section_path":chunk['section'].split(' / '),"page_no":chunk['page_no'],
                "source_locator":chunk['source_locator'],"content":chunk['text'],"embedding":vec})
        client.table("kb_chunks_v15").upsert(objects,on_conflict="document_id,index_id,ordinal").execute()
        update_job(job_id,processed_chunks=min(first+12,len(chunks)))
    # Confirm exactly the expected number of indexed rows BEFORE making them searchable.
    persisted = (client.table("kb_chunks_v15")
        .select("id", count="exact", head=True)
        .eq("index_id",job_id).eq("document_id",doc_id).eq("user_id",uid)
        .execute())
    if persisted.count != len(chunks):
        raise ValueError(f"Indexed chunk count mismatch: expected {len(chunks)}, stored {persisted.count}")
    # Activate only while the document still belongs to this user and remains parsed.
    activated = (client.table("kb_documents")
        .update({"active_index_id":job_id,"active_index_version":"v15","status":"ready"})
        .eq("id",doc_id).eq("user_id",uid).in_("status",["ready","indexing"])
        .execute())
    if not activated.data:
        raise ValueError("Document changed or was deleted during indexing; index was not activated")
    update_job(job_id,status="completed",completed_at=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),error_code=None)
    print(f"indexed doc={doc_id} chunks={len(chunks)}")


def recover_stalled():
    """Recover only jobs with no progress heartbeat for a long grace period.

    Safe when scheduled every few minutes; does not interfere with active workers.
    A second failure after MAX_ATTEMPTS requires explicit user retry.
    """
    cutoff=(datetime.now(timezone.utc)-timedelta(minutes=STALE_AFTER_MINUTES)).isoformat()
    rows=(client.table("kb_index_jobs").select("id,updated_at,attempt_count")
          .eq("status","processing").lt("updated_at",cutoff).limit(25).execute().data or [])
    for row in rows:
        status='failed' if int(row.get('attempt_count') or 0)>=MAX_ATTEMPTS else 'pending'
        # Compare update timestamp to avoid reclaiming an actively progressing worker.
        result=(client.table("kb_index_jobs").update({
            "status":status,
            "error_code":"worker_interrupted" if status=='failed' else "worker_retry",
            "updated_at":datetime.now(timezone.utc).isoformat(),
        }).eq("id",row['id']).eq("status","processing")
          .eq("updated_at",row['updated_at']).execute())
        if result.data:
            print(f"recovered stalled job={row['id']} new_status={status}")

def once(max_jobs:int=1):
    recover_stalled()
    count=0
    while count<max_jobs:
        claimed=client.rpc("kb_v15_claim_job",{}).execute().data or []
        if not claimed: break
        job=claimed[0];count+=1
        try: process_one(job)
        except Exception as exc:
            print(f"failed job={job['id']} error={type(exc).__name__}: {str(exc)[:180]}")
            update_job(job['id'],status="failed",error_code=type(exc).__name__)
    return count

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--max-jobs',type=int,default=1)
    opts=parser.parse_args()
    count=once(max_jobs=min(max(1,opts.max_jobs),20))
    print(f"processed {count} job(s)")
