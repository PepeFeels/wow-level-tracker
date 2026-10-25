"""Bounded SavedVariables data reader. Never executes Lua or evaluates expressions.

Accept one GuildLevelTrackerDB assignment containing literal tables, quoted
strings, numbers, booleans and nil. Unsupported syntax fails closed.
"""
import re
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_DEPTH = 32
MAX_FIELDS = 10_000


class SavedVariablesError(ValueError):
    pass


class Reader:
    def __init__(self, text):
        if not isinstance(text, str) or len(text) > MAX_BYTES:
            raise SavedVariablesError('SavedVariables exceeds size limit')
        if len(text.encode('utf-8')) > MAX_BYTES:
            raise SavedVariablesError('SavedVariables exceeds size limit')
        self.text, self.pos, self.fields = text.lstrip('\ufeff'), 0, 0

    def space(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith('--', self.pos):
                if self.text.startswith('--[', self.pos):
                    raise SavedVariablesError('Long comments are unsupported')
                end = self.text.find('\n', self.pos)
                self.pos = len(self.text) if end < 0 else end + 1
            else:
                break

    def take(self, token):
        self.space()
        if self.text.startswith(token, self.pos):
            self.pos += len(token)
            return True
        return False

    def expect(self, token):
        if not self.take(token):
            raise SavedVariablesError('Unsupported or malformed SavedVariables syntax')

    def identifier(self):
        self.space()
        match = re.match(r'[A-Za-z_][A-Za-z_0-9]*', self.text[self.pos:])
        if not match:
            raise SavedVariablesError('Expected literal field')
        self.pos += len(match[0])
        return match[0]

    def string(self):
        quote = self.text[self.pos]
        self.pos += 1
        data = bytearray()
        escapes = {'a': 7, 'b': 8, 'f': 12, 'n': 10, 'r': 13, 't': 9, 'v': 11,
                   '\\': 92, '"': 34, "'": 39}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                try:
                    return data.decode('utf-8')
                except UnicodeDecodeError as exc:
                    raise SavedVariablesError('Invalid UTF-8 string') from exc
            if char in '\r\n':
                raise SavedVariablesError('Unescaped newline in string')
            if char != '\\':
                data.extend(char.encode('utf-8'))
                continue
            if self.pos >= len(self.text):
                break
            escaped = self.text[self.pos]
            self.pos += 1
            if escaped in escapes:
                data.append(escapes[escaped])
            elif escaped in '0123456789':
                digits = escaped
                while len(digits) < 3 and self.pos < len(self.text) and self.text[self.pos] in '0123456789':
                    digits += self.text[self.pos]
                    self.pos += 1
                if int(digits) > 255:
                    raise SavedVariablesError('Invalid decimal escape')
                data.append(int(digits))
            else:
                raise SavedVariablesError('Unsupported string escape')
        raise SavedVariablesError('Unterminated string')

    def value(self, depth=0):
        self.space()
        if depth > MAX_DEPTH:
            raise SavedVariablesError('SavedVariables nesting limit exceeded')
        if self.pos >= len(self.text):
            raise SavedVariablesError('Incomplete SavedVariables')
        char = self.text[self.pos]
        if char in '\"\'':
            return self.string()
        if char == '{':
            self.pos += 1
            result, array_index = {}, 1
            while not self.take('}'):
                self.fields += 1
                if self.fields > MAX_FIELDS:
                    raise SavedVariablesError('SavedVariables field limit exceeded')
                if self.take('['):
                    key = self.value(depth + 1)
                    if type(key) not in (str, int):
                        raise SavedVariablesError('Unsupported table key')
                    self.expect(']')
                    self.expect('=')
                    value = self.value(depth + 1)
                else:
                    self.space()
                    start = self.pos
                    match = re.match(r'[A-Za-z_][A-Za-z_0-9]*\s*=', self.text[start:])
                    if match:
                        key = self.identifier()
                        self.expect('=')
                        value = self.value(depth + 1)
                    else:
                        key, array_index = array_index, array_index + 1
                        value = self.value(depth + 1)
                if key in result:
                    raise SavedVariablesError('Duplicate table field')
                result[key] = value
                if self.take(',') or self.take(';'):
                    continue
                self.expect('}')
                break
            return result
        match = re.match(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', self.text[self.pos:])
        if match:
            self.pos += len(match[0])
            return float(match[0]) if any(c in match[0] for c in '.eE') else int(match[0])
        word = self.identifier()
        if word not in ('true', 'false', 'nil'):
            raise SavedVariablesError('Executable Lua is not accepted')
        return {'true': True, 'false': False, 'nil': None}[word]


def read_database(text):
    reader = Reader(text)
    if reader.identifier() != 'GuildLevelTrackerDB':
        raise SavedVariablesError('Unexpected SavedVariables root')
    reader.expect('=')
    result = reader.value()
    reader.take(';')
    reader.space()
    if reader.pos != len(reader.text) or not isinstance(result, dict):
        raise SavedVariablesError('Unexpected trailing data or root type')
    return result


def valid_text(value, maximum=80):
    return (isinstance(value, str) and 0 < len(value.encode('utf-8')) <= maximum
            and not any(ord(c) < 32 or ord(c) == 127 or c in '{}"\\|' for c in value))


def characters_from_database(db):
    if 'characters' in db:
        table = db['characters']
        if not isinstance(table, dict):
            raise SavedVariablesError('Missing or malformed character table')
        legacy_shape = False
    else:
        # Older installed addon versions stored records directly beside the
        # claim table. Read those records without interpreting claim material.
        table = {key: value for key, value in db.items()
                 if key not in ('claim', 'claims')}
        legacy_shape = True
    records, seen = [], set()
    for key, record in table.items():
        if not valid_text(key, 161) or not isinstance(record, dict):
            raise SavedVariablesError('Malformed character record')
        class_name = record.get('classFile') if legacy_shape else None
        if class_name is None:
            class_name = record.get('class')
        if not all(valid_text(value) for value in
                   (record.get('name'), record.get('realm'), class_name)):
            raise SavedVariablesError('Unsupported character text')
        if type(record.get('level')) is not int or not 1 <= record['level'] <= 60:
            raise SavedVariablesError('Unsupported character level')
        identity = (record['name'], record['realm'])
        if identity in seen:
            raise SavedVariablesError('Duplicate character identity; no requests sent')
        seen.add(identity)
        records.append({'name': record['name'], 'realm': record['realm'],
                        'class': class_name, 'level': record['level']})
    return records


def claims_from_database(db):
    # Legacy test protocol only; never a replacement for browser authentication.
    claims, seen = [], set()
    for section in ('claim', 'claims'):
        table = db.get(section, {})
        if not isinstance(table, dict):
            raise SavedVariablesError('Malformed legacy claim table')
        for key, record in table.items():
            if not isinstance(record, dict):
                raise SavedVariablesError('Malformed legacy claim')
            if 'code' not in record:
                continue
            if not isinstance(key, str) or '-' not in key or not valid_text(record['code'], 256):
                raise SavedVariablesError('Malformed legacy claim')
            realm, name = key.rsplit('-', 1)
            if not valid_text(name) or not valid_text(realm) or (name, realm) in seen:
                raise SavedVariablesError('Ambiguous legacy claim')
            seen.add((name, realm))
            claims.append({'name': name, 'realm': realm, 'code': record['code']})
    return claims


def read_file(path):
    # Read at most limit+1 even if the file changes after stat. Never write it.
    with Path(path).open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise SavedVariablesError('SavedVariables exceeds size limit')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise SavedVariablesError('SavedVariables must be UTF-8') from exc
