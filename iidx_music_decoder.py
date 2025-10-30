#!/usr/bin/env python3
import struct

class IIDXMusicDecoder:
    """Decoder for Beatmania IIDX music_data.bin files."""
    
    ENTRY_SIZE = 0x7F8  # 2040 bytes per entry
    
    def __init__(self, filename):
        with open(filename, 'rb') as f:
            self.data = f.read()
        self.parse_header()
        # Start at the "5.1.1" song (ID 1000) to exclude garbage data
        # This is at offset 0x203B0 and should be the first entry in our output
        self.first_entry_offset = 0x203B0
        print(f'First entry starts at: 0x{self.first_entry_offset:X} (5.1.1 song)')
    
    def parse_header(self):
        """Parse the IIDX file header."""
        self.magic = self.data[0:4].decode('ascii')
        self.header_size = struct.unpack('<I', self.data[4:8])[0]
        self.version_info = struct.unpack('<HH', self.data[8:12])
        self.data_offset = struct.unpack('<I', self.data[12:16])[0]
        
        print(f'Magic: {self.magic}')
        print(f'Header size: {self.header_size} bytes')
        print(f'Version: {self.version_info}') 
        print(f'Data offset: 0x{self.data_offset:X}')
    

    def read_string(self, offset, encoding='ascii', max_length=None):
        """Read a null-terminated string from the data."""
        if encoding == 'utf-16le':
            # UTF-16LE uses 2-byte null terminators
            end = offset
            while end < len(self.data) - 1:
                if self.data[end] == 0 and self.data[end + 1] == 0:
                    break
                end += 2
            try:
                decoded = self.data[offset:end].decode(encoding).strip()
                return decoded
            except Exception as e:
                print(f"DEBUG: UTF-16LE decode failed at 0x{offset:X}, bytes: {self.data[offset:min(offset+32, len(self.data))].hex()}, error: {e}")
                return ""
        else:
            # Single-byte encodings use single null terminator
            end = offset
            while end < len(self.data) and self.data[end] != 0:
                end += 1
            try:
                decoded = self.data[offset:end].decode(encoding, errors='replace').strip()
                return decoded
            except Exception as e:
                print(f"DEBUG: {encoding} decode failed at 0x{offset:X}, bytes: {self.data[offset:min(offset+32, len(self.data))].hex()}, error: {e}")
                return ""
    
    def decode_entry(self, entry_index):
        """Decode a single song entry."""
        offset = self.first_entry_offset + (entry_index * self.ENTRY_SIZE)
        
        # Check if we can at least read the essential fields (raw ID)
        raw_id_offset = offset + 0x67C
        if offset >= len(self.data) or raw_id_offset + 1 >= len(self.data):
            return None
        
        # Final corrected structure - entries start at Japanese title:
        # 0x000: Real Title (UTF-16LE, null-terminated) - Japanese title  
        # 0x100: Ticker Title (Shift-JIS, null-terminated) - 0x100 bytes after real title
        # 0x140: Genre (UTF-16LE, null-terminated) - 0x40 bytes after ticker title
        # 0x1C0: Artist (UTF-16LE, null-terminated) - 0xC0 bytes after ticker title
        # 0x67C: Raw ID (16-bit little-endian integer) - verified position
        
        real_title = ""
        ticker_title = ""
        genre = ""
        artist = ""
        
        # Read real title (UTF-16LE at entry start)
        if offset < len(self.data):
            real_title = self.read_string(offset, 'utf-16le')
        
        # Read ticker title (Shift-JIS at +0x100)
        if offset + 0x100 < len(self.data):
            ticker_title = self.read_string(offset + 0x100, 'shift-jis')
        
        # Read genre (UTF-16LE at +0x140)
        if offset + 0x140 < len(self.data):
            genre = self.read_string(offset + 0x140, 'utf-16le')
            
        # Read artist (UTF-16LE at +0x1C0)
        if offset + 0x1C0 < len(self.data):
            artist = self.read_string(offset + 0x1C0, 'utf-16le')
        
        # Read raw ID as 16-bit little-endian integer for the decimal value
        raw_id = struct.unpack('<H', self.data[raw_id_offset:raw_id_offset + 2])[0]
        
        # For hex display, read the same bytes as big-endian to get the desired format
        # Hacky, but works for display purposes. Just maybe don't treat this as the actual ID.
        raw_id_hex_value = struct.unpack('>H', self.data[raw_id_offset:raw_id_offset + 2])[0]
        raw_id_hex_be = f'0x{raw_id_hex_value:04X}'
        
        return {
            'index': entry_index,
            'offset': f'0x{offset:X}',
            'real_title': real_title,
            'ticker_title': ticker_title,
            'genre': genre, 
            'artist': artist,
            'raw_id': raw_id,
            'raw_id_hex': raw_id_hex_be
        }
    
    def decode_all_entries(self, max_entries=None):
        """Decode all song entries."""
        entries = []
        
        # Keep trying entries until we can't decode anymore
        # Don't rely on file size calculations since the last entry might be partial for some reason
        entry_index = 0
        
        while True:
            if max_entries and entry_index >= max_entries:
                break
                
            entry = self.decode_entry(entry_index)
            if entry is None:
                break
                
            # Include entries even if title is empty or problematic
            entries.append(entry)
            entry_index += 1
        
        return entries
    
    def export_to_csv(self, filename='music_data.csv'):
        """Export decoded entries to CSV file."""
        import csv
        
        entries = self.decode_all_entries()
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Index', 'Offset', 'Real_Title', 'Ticker_Title', 'Genre', 'Artist', 'Raw_ID', 'Raw_ID_Hex'])
            
            for entry in entries:
                writer.writerow([
                    entry['index'],
                    entry['offset'], 
                    entry['real_title'],
                    entry['ticker_title'],
                    entry['genre'],
                    entry['artist'],
                    entry['raw_id'],
                    entry['raw_id_hex']
                ])
        
        print(f'Exported {len(entries)} entries to {filename}')

def main():
    print('=== BEATMANIA IIDX MUSIC DATA DECODER ===')
    
    decoder = IIDXMusicDecoder('stuff/music_data.bin')
    
    print(f'\n=== SAMPLE ENTRIES ===')
    # Show first 10 entries
    sample_entries = decoder.decode_all_entries(10)
    
    for entry in sample_entries:
        # Use repr() to safely display Unicode strings in console
        print(f"Entry {entry['index']:3d}: Real: {repr(entry['real_title'])}")
        print(f"             Ticker: {repr(entry['ticker_title'])}")
        print(f"             Genre: {repr(entry['genre'])}")  
        print(f"             Artist: {repr(entry['artist'])}")
        print(f"             Raw ID: {entry['raw_id']} ({entry['raw_id_hex']})")
        print()
    
    # Export all entries
    print('=== EXPORTING ALL ENTRIES ===')
    decoder.export_to_csv('music_data_decoded.csv')

if __name__ == '__main__':
    main()