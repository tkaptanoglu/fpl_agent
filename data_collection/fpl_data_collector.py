# fpl_data_collector.py
"""
FPL Data Collection Module
Handles all data fetching from the Fantasy Premier League API
"""

import requests
import json
import time
from typing import Dict, List, Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FPLDataCollector:
    """Main class for collecting data from FPL API"""
    
    BASE_URL = "https://fantasy.premierleague.com/api"
    
    def __init__(self, rate_limit_delay: float = 1.0):
        """
        Initialize the data collector
        
        Args:
            rate_limit_delay: Seconds to wait between API calls to avoid rate limiting
        """
        self.rate_limit_delay = rate_limit_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        
    def _make_request(self, endpoint: str) -> Optional[Dict]:
        """
        Make a request to the FPL API with error handling
        
        Args:
            endpoint: API endpoint (without base URL)
            
        Returns:
            JSON response as dictionary or None if failed
        """
        url = f"{self.BASE_URL}/{endpoint}"
        try:
            logger.info(f"Fetching data from: {endpoint}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            time.sleep(self.rate_limit_delay)  # Rate limiting
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {endpoint}: {str(e)}")
            return None
    
    def get_bootstrap_static(self) -> Optional[Dict]:
        """
        Get the main bootstrap-static data containing:
        - All players
        - All teams
        - All game settings
        - Current gameweek info
        
        Returns:
            Dictionary with comprehensive FPL data
        """
        return self._make_request("bootstrap-static/")
    
    def get_all_players(self) -> Optional[List[Dict]]:
        """
        Get list of all players with their current stats
        
        Returns:
            List of player dictionaries
        """
        data = self.get_bootstrap_static()
        if data:
            return data.get('elements', [])
        return None
    
    def get_all_teams(self) -> Optional[List[Dict]]:
        """
        Get list of all Premier League teams
        
        Returns:
            List of team dictionaries
        """
        data = self.get_bootstrap_static()
        if data:
            return data.get('teams', [])
        return None
    
    def get_gameweek_info(self) -> Optional[List[Dict]]:
        """
        Get information about all gameweeks
        
        Returns:
            List of gameweek dictionaries
        """
        data = self.get_bootstrap_static()
        if data:
            return data.get('events', [])
        return None
    
    def get_current_gameweek(self) -> Optional[int]:
        """
        Get the current active gameweek number
        
        Returns:
            Current gameweek number or None
        """
        gameweeks = self.get_gameweek_info()
        if gameweeks:
            for gw in gameweeks:
                if gw.get('is_current'):
                    return gw.get('id')
        return None
    
    def get_next_gameweek(self) -> Optional[int]:
        """
        Get the next gameweek number
        
        Returns:
            Next gameweek number or None
        """
        gameweeks = self.get_gameweek_info()
        if gameweeks:
            for gw in gameweeks:
                if gw.get('is_next'):
                    return gw.get('id')
        return None
    
    def get_player_detailed_data(self, player_id: int) -> Optional[Dict]:
        """
        Get detailed data for a specific player including:
        - Fixture history
        - Season history
        - Past seasons
        
        Args:
            player_id: The player's ID
            
        Returns:
            Dictionary with detailed player data
        """
        return self._make_request(f"element-summary/{player_id}/")
    
    def get_fixtures(self, gameweek: Optional[int] = None) -> Optional[List[Dict]]:
        """
        Get fixture list, optionally filtered by gameweek
        
        Args:
            gameweek: Optional gameweek number to filter by
            
        Returns:
            List of fixture dictionaries
        """
        endpoint = "fixtures/"
        if gameweek:
            endpoint += f"?event={gameweek}"
        return self._make_request(endpoint)
    
    def get_manager_team(self, manager_id: int) -> Optional[Dict]:
        """
        Get a manager's team information
        
        Args:
            manager_id: The manager's ID
            
        Returns:
            Dictionary with manager data
        """
        return self._make_request(f"entry/{manager_id}/")
    
    def get_manager_picks(self, manager_id: int, gameweek: int) -> Optional[Dict]:
        """
        Get a manager's team picks for a specific gameweek
        
        Args:
            manager_id: The manager's ID
            gameweek: The gameweek number
            
        Returns:
            Dictionary with picks data
        """
        return self._make_request(f"entry/{manager_id}/event/{gameweek}/picks/")
    
    def get_manager_history(self, manager_id: int) -> Optional[Dict]:
        """
        Get a manager's history (current season and past seasons)
        
        Args:
            manager_id: The manager's ID
            
        Returns:
            Dictionary with history data
        """
        return self._make_request(f"entry/{manager_id}/history/")
    
    def get_manager_transfers(self, manager_id: int) -> Optional[List[Dict]]:
        """
        Get a manager's transfer history
        
        Args:
            manager_id: The manager's ID
            
        Returns:
            List of transfer dictionaries
        """
        return self._make_request(f"entry/{manager_id}/transfers/")
    
    def get_live_gameweek_data(self, gameweek: int) -> Optional[Dict]:
        """
        Get live data for a specific gameweek (bonus points, etc.)
        
        Args:
            gameweek: The gameweek number
            
        Returns:
            Dictionary with live gameweek data
        """
        return self._make_request(f"event/{gameweek}/live/")
    
    def get_player_summary(self, player_id: int) -> Optional[Dict]:
        """
        Get a summary of player data combining bootstrap and detailed data
        
        Args:
            player_id: The player's ID
            
        Returns:
            Dictionary with combined player summary
        """
        all_players = self.get_all_players()
        if not all_players:
            return None
        
        player_basic = next((p for p in all_players if p['id'] == player_id), None)
        if not player_basic:
            return None
        
        player_detailed = self.get_player_detailed_data(player_id)
        
        return {
            'basic_info': player_basic,
            'detailed_info': player_detailed
        }
    
    def get_team_players(self, team_id: int) -> Optional[List[Dict]]:
        """
        Get all players from a specific team
        
        Args:
            team_id: The team's ID
            
        Returns:
            List of player dictionaries from that team
        """
        all_players = self.get_all_players()
        if all_players:
            return [p for p in all_players if p['team'] == team_id]
        return None
    
    def get_top_players_by_points(self, limit: int = 10) -> Optional[List[Dict]]:
        """
        Get top players sorted by total points
        
        Args:
            limit: Number of players to return
            
        Returns:
            List of top player dictionaries
        """
        all_players = self.get_all_players()
        if all_players:
            sorted_players = sorted(
                all_players, 
                key=lambda x: x['total_points'], 
                reverse=True
            )
            return sorted_players[:limit]
        return None


class FPLDataValidator:
    """Validates and cleans FPL data"""
    
    @staticmethod
    def validate_player_data(player: Dict) -> bool:
        """
        Validate that player data has required fields
        
        Args:
            player: Player dictionary
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = [
            'id', 'web_name', 'team', 'element_type', 
            'now_cost', 'total_points'
        ]
        return all(field in player for field in required_fields)
    
    @staticmethod
    def clean_player_data(player: Dict) -> Dict:
        """
        Clean and normalize player data
        
        Args:
            player: Raw player dictionary
            
        Returns:
            Cleaned player dictionary
        """
        cleaned = player.copy()
        
        # Convert cost from tenths to actual pounds
        if 'now_cost' in cleaned:
            cleaned['now_cost_pounds'] = cleaned['now_cost'] / 10.0
        
        # Add availability flag
        cleaned['is_available'] = (
            cleaned.get('status') == 'a' and 
            cleaned.get('chance_of_playing_next_round', 100) > 0
        )
        
        # Calculate form as float
        if 'form' in cleaned and cleaned['form']:
            try:
                cleaned['form_float'] = float(cleaned['form'])
            except (ValueError, TypeError):
                cleaned['form_float'] = 0.0
        
        return cleaned
    
    @staticmethod
    def validate_fixture_data(fixture: Dict) -> bool:
        """
        Validate that fixture data has required fields
        
        Args:
            fixture: Fixture dictionary
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['id', 'team_h', 'team_a', 'event']
        return all(field in fixture for field in required_fields)


class HistoricalDataAggregator:
    """Aggregates and stores historical data"""
    
    def __init__(self, collector: FPLDataCollector):
        """
        Initialize with a data collector instance
        
        Args:
            collector: FPLDataCollector instance
        """
        self.collector = collector
    
    def collect_full_snapshot(self) -> Dict:
        """
        Collect a complete snapshot of all current data
        
        Returns:
            Dictionary with all collected data and timestamp
        """
        logger.info("Collecting full data snapshot...")
        
        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'players': self.collector.get_all_players(),
            'teams': self.collector.get_all_teams(),
            'gameweeks': self.collector.get_gameweek_info(),
            'current_gameweek': self.collector.get_current_gameweek(),
            'fixtures': self.collector.get_fixtures(),
        }
        
        logger.info("Full snapshot collected successfully")
        return snapshot
    
    def save_snapshot_to_file(self, snapshot: Dict, filename: str):
        """
        Save snapshot to a JSON file
        
        Args:
            snapshot: Snapshot dictionary
            filename: Path to save file
        """
        try:
            with open(filename, 'w') as f:
                json.dump(snapshot, f, indent=2)
            logger.info(f"Snapshot saved to {filename}")
        except IOError as e:
            logger.error(f"Failed to save snapshot: {str(e)}")
    
    def load_snapshot_from_file(self, filename: str) -> Optional[Dict]:
        """
        Load snapshot from a JSON file
        
        Args:
            filename: Path to load file from
            
        Returns:
            Snapshot dictionary or None if failed
        """
        try:
            with open(filename, 'r') as f:
                snapshot = json.load(f)
            logger.info(f"Snapshot loaded from {filename}")
            return snapshot
        except IOError as e:
            logger.error(f"Failed to load snapshot: {str(e)}")
            return None
    
    def get_player_history_summary(self, player_id: int) -> Optional[Dict]:
        """
        Get a summary of player's historical performance
        
        Args:
            player_id: The player's ID
            
        Returns:
            Dictionary with historical summary
        """
        detailed_data = self.collector.get_player_detailed_data(player_id)
        if not detailed_data:
            return None
        
        history = detailed_data.get('history', [])
        
        if not history:
            return None
        
        total_points = sum(gw['total_points'] for gw in history)
        games_played = len(history)
        
        return {
            'player_id': player_id,
            'games_played': games_played,
            'total_points': total_points,
            'average_points': total_points / games_played if games_played > 0 else 0,
            'minutes_played': sum(gw['minutes'] for gw in history),
            'goals_scored': sum(gw['goals_scored'] for gw in history),
            'assists': sum(gw['assists'] for gw in history),
            'clean_sheets': sum(gw['clean_sheets'] for gw in history),
            'history_data': history
        }


# Example usage and testing
if __name__ == "__main__":
    # Initialize collector
    collector = FPLDataCollector(rate_limit_delay=1.0)
    
    # Test basic data collection
    print("=" * 50)
    print("Testing FPL Data Collector")
    print("=" * 50)
    
    # Get current gameweek
    current_gw = collector.get_current_gameweek()
    print(f"\nCurrent Gameweek: {current_gw}")
    
    # Get top 5 players
    print("\nTop 5 Players by Points:")
    top_players = collector.get_top_players_by_points(limit=5)
    if top_players:
        for i, player in enumerate(top_players, 1):
            print(f"{i}. {player['web_name']} - {player['total_points']} points (£{player['now_cost']/10}m)")
    
    # Get all teams
    print("\nPremier League Teams:")
    teams = collector.get_all_teams()
    if teams:
        for team in teams[:5]:  # Show first 5
            print(f"- {team['name']}")
    
    # Test data validation
    print("\nTesting Data Validation:")
    validator = FPLDataValidator()
    if top_players and len(top_players) > 0:
        is_valid = validator.validate_player_data(top_players[0])
        print(f"First player data is valid: {is_valid}")
        
        cleaned = validator.clean_player_data(top_players[0])
        print(f"Player cost in pounds: £{cleaned.get('now_cost_pounds')}m")
        print(f"Player is available: {cleaned.get('is_available')}")
    
    # Test historical aggregator
    print("\nTesting Historical Data Aggregator:")
    aggregator = HistoricalDataAggregator(collector)
    
    # Collect and save snapshot
    snapshot = aggregator.collect_full_snapshot()
    print(f"Snapshot collected at: {snapshot['timestamp']}")
    print(f"Total players in snapshot: {len(snapshot['players']) if snapshot['players'] else 0}")
    print(f"Total teams in snapshot: {len(snapshot['teams']) if snapshot['teams'] else 0}")
    
    # Save snapshot (optional - comment out if you don't want to create files yet)
    # aggregator.save_snapshot_to_file(snapshot, 'fpl_snapshot.json')
    
    print("\n" + "=" * 50)
    print("Data Collection Module Test Complete!")
    print("=" * 50)
