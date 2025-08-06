"""
TFS Client Manager
Manages TFS API connections and authentication
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

try:
    from requests_ntlm import HttpNtlmAuth
    from requests.exceptions import ConnectionError as CErr
    from requests.exceptions import HTTPError
    from tfs import TFSAPI
    TFS_AVAILABLE = True
except ImportError:
    TFS_AVAILABLE = False

logger = logging.getLogger(__name__)

class TFSClientManager:
    """Manages TFS API connections and operations"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = None
        self.is_connected = False
        
    async def initialize(self):
        """Initialize TFS connection"""
        if not TFS_AVAILABLE:
            logger.warning("TFS libraries not available")
            return False
            
        try:
            # Try PAT authentication first
            if self.config.get('tfs_pat'):
                self.client = TFSAPI(
                    self.config['tfs_url'],
                    project=self.config['tfs_project'],
                    pat=self.config['tfs_pat']
                )
            # Fall back to username/password
            elif self.config.get('tfs_username') and self.config.get('tfs_password'):
                if self.config['tfs_username'] != "sso":
                    self.client = TFSAPI(
                        self.config['tfs_url'],
                        project=self.config['tfs_project'],
                        user=self.config['tfs_username'],
                        password=self.config['tfs_password'],
                        auth_type=HttpNtlmAuth
                    )
                else:
                    logger.error("SSO authentication not supported in this context")
                    return False
            else:
                logger.error("No valid authentication method configured")
                return False
                
            # Test connection
            self.is_connected = await self._test_connection()
            return self.is_connected
            
        except Exception as e:
            logger.error(f"Failed to initialize TFS client: {e}")
            return False
    
    async def _test_connection(self) -> bool:
        """Test TFS connection"""
        try:
            if self.client:
                # Try to run a simple query to test connection
                test_query = "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project"
                result = self.client.run_query(test_query)
                logger.info("TFS connection test successful")
                return True
        except Exception as e:
            logger.error(f"TFS connection test failed: {e}")
            return False
        return False
    
    def get_workitem(self, workitem_id: str):
        """Get work item by ID"""
        if not self.client:
            return None
            
        try:
            return self.client.get_workitem(workitem_id)
        except CErr:
            logger.error("Cannot reach TFS, check network and VPN connections")
            return None
        except HTTPError as e:
            logger.error(f"HTTP error getting work item {workitem_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting work item {workitem_id}: {e}")
            return None
    
    def run_query(self, query: str):
        """Execute TFS query"""
        if not self.client:
            return None
            
        try:
            return self.client.run_query(query)
        except CErr:
            logger.error("Cannot reach TFS, check network and VPN connections")
            return None
        except HTTPError as e:
            logger.error(f"HTTP error running query: {e}")
            return None
        except Exception as e:
            logger.error(f"Error running query: {e}")
            return None
    
    def get_linked_workitems(self, workitem, link_type="*"):
        """Get linked work items"""
        linked_workitems = []
        
        if not hasattr(workitem, 'relations') or workitem.relations is None:
            return linked_workitems
            
        for relation in workitem.relations:
            if link_type in ('*', relation.rel):
                try:
                    linked_workitem = self.get_workitem(int(relation.id))
                    if linked_workitem:
                        linked_workitems.append({
                            'workitem': linked_workitem,
                            'relation_type': relation.rel,
                            'relation_id': relation.id
                        })
                except Exception as e:
                    logger.error(f"Error getting linked work item {relation.id}: {e}")
                    continue
                    
        return linked_workitems
    
    def search_workitems(self, keywords: str, filters: Dict[str, Any] = None, limit: int = 50):
        """Search work items with keywords and filters"""
        if not self.client:
            return []
            
        # Build WIQL query
        query_parts = [
            "SELECT [System.Id], [System.Title], [System.WorkItemType], [System.State],",
            "[System.AssignedTo], [System.Priority], [System.CreatedDate], [System.ChangedDate]",
            "FROM WorkItems WHERE"
        ]
        
        conditions = []
        
        # Keywords search
        if keywords:
            keyword_condition = f"([System.Title] CONTAINS '{keywords}' OR [System.Description] CONTAINS '{keywords}')"
            conditions.append(keyword_condition)
        
        # Apply filters
        if filters:
            if filters.get('work_item_type'):
                conditions.append(f"[System.WorkItemType] = '{filters['work_item_type']}'")
            if filters.get('state'):
                conditions.append(f"[System.State] = '{filters['state']}'")
            if filters.get('assigned_to'):
                conditions.append(f"[System.AssignedTo] = '{filters['assigned_to']}'")
            if filters.get('area_path'):
                conditions.append(f"[System.AreaPath] UNDER '{filters['area_path']}'")
            if filters.get('iteration_path'):
                conditions.append(f"[System.IterationPath] UNDER '{filters['iteration_path']}'")
            if filters.get('priority'):
                conditions.append(f"[Microsoft.VSTS.Common.Priority] = {filters['priority']}")
                
            # Date range filter
            if filters.get('days_back'):
                date_threshold = (datetime.now() - timedelta(days=filters['days_back'])).strftime('%Y-%m-%d')
                conditions.append(f"[System.ChangedDate] >= '{date_threshold}'")
        
        # Combine query
        if conditions:
            query = " ".join(query_parts) + " " + " AND ".join(conditions)
        else:
            query = " ".join(query_parts) + " [System.TeamProject] = @project"
            
        query += " ORDER BY [System.ChangedDate] DESC"
        
        try:
            results = self.run_query(query)
            if results and len(results) > limit:
                return results[:limit]
            return results or []
        except Exception as e:
            logger.error(f"Error searching work items: {e}")
            return []
    
    def get_project_statistics(self, days_back: int = 30) -> Dict[str, Any]:
        """Get project statistics"""
        if not self.client:
            return {}
            
        try:
            # Get basic counts
            stats = {}
            
            # Total work items
            total_query = "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project"
            total_results = self.run_query(total_query)
            stats['total_workitems'] = len(total_results) if total_results else 0
            
            # Work items by type
            type_query = """
            SELECT [System.WorkItemType], COUNT([System.Id]) as Count 
            FROM WorkItems 
            WHERE [System.TeamProject] = @project 
            GROUP BY [System.WorkItemType]
            """
            
            # Work items by state
            state_query = """
            SELECT [System.State], COUNT([System.Id]) as Count 
            FROM WorkItems 
            WHERE [System.TeamProject] = @project 
            GROUP BY [System.State]
            """
            
            # Recent activity
            if days_back > 0:
                date_threshold = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
                recent_query = f"""
                SELECT [System.Id] FROM WorkItems 
                WHERE [System.TeamProject] = @project 
                AND [System.ChangedDate] >= '{date_threshold}'
                """
                recent_results = self.run_query(recent_query)
                stats['recent_activity'] = len(recent_results) if recent_results else 0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting project statistics: {e}")
            return {}
    
    async def cleanup(self):
        """Cleanup resources"""
        self.is_connected = False
        self.client = None
        logger.info("TFS client cleaned up")
