"""Pydantic models for API request/response validation."""

from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class NodePositionUpdate(BaseModel):
    node_id: str
    x: float
    y: float


class PositionUpdateRequest(BaseModel):
    positions: List[NodePositionUpdate]


class NodeCreateRequest(BaseModel):
    label: str
    node_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class NodeUpdateRequest(BaseModel):
    label: Optional[str] = None
    node_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class EdgeCreateRequest(BaseModel):
    source_id: str
    target_id: str
    relationship_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class EdgeUpdateRequest(BaseModel):
    source_id: Optional[str] = None
    target_id: Optional[str] = None
    relationship_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class GraphCreateRequest(BaseModel):
    name: str
