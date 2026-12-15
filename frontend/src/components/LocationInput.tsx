import { useEffect, useRef, useState } from 'react';
import { CircleNotch, MagnifyingGlass, MapPin } from '@phosphor-icons/react';
import { geocode } from '../api';
import type { Location } from '../types';

interface Props {
  id: string;
  label: string;
  value: Location | null;
  onChange: (location: Location | null) => void;
  placeholder: string;
}

export default function LocationInput({ id, label, value, onChange, placeholder }: Props) {
  const [text, setText] = useState(value?.label ?? '');
  const [results, setResults] = useState<Location[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [activeIndex, setActiveIndex] = useState(-1);
  const request = useRef<AbortController | null>(null);
  const internalEdit = useRef(false);

  useEffect(() => {
    if (internalEdit.current) {
      internalEdit.current = false;
      return;
    }
    setText(value?.label ?? '');
  }, [value]);
  useEffect(() => () => request.current?.abort(), []);

  async function search() {
    if (value || text.trim().length < 3) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoading(true);
    setSearchError('');
    try {
      const response = await geocode(text.trim(), controller.signal);
      setResults(response.results);
      setOpen(true);
      setActiveIndex(-1);
      if (!response.results.length) setSearchError('No matching places found.');
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return;
      setResults([]);
      setSearchError('Place search is unavailable. Try again.');
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  function choose(location: Location) {
    setText(location.label);
    onChange(location);
    setOpen(false);
    setResults([]);
    setSearchError('');
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter' && (!open || activeIndex < 0)) {
      event.preventDefault();
      search();
      return;
    }
    if (!open || !results.length) return;
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveIndex((index) => Math.min(index + 1, results.length - 1));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveIndex((index) => Math.max(index - 1, 0));
    } else if (event.key === 'Enter' && activeIndex >= 0) {
      event.preventDefault();
      choose(results[activeIndex]);
    } else if (event.key === 'Escape') {
      setOpen(false);
    }
  }

  return (
    <div className="field location-field">
      <label htmlFor={id}>{label}</label>
      <div className="location-input-wrap">
        <MapPin size={18} weight="bold" aria-hidden="true" />
        <input
          id={id}
          value={text}
          onChange={(event) => {
            internalEdit.current = true;
            setText(event.target.value);
            onChange(null);
            setOpen(false);
            setSearchError('');
          }}
          onFocus={() => results.length && setOpen(true)}
          onBlur={() => window.setTimeout(() => setOpen(false), 120)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          autoComplete="off"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open && results.length > 0}
          aria-controls={`${id}-suggestions`}
          aria-activedescendant={activeIndex >= 0 ? `${id}-option-${activeIndex}` : undefined}
          aria-describedby={`${id}-help`}
          required
        />
        <button type="button" className="location-search" onClick={search} disabled={loading || Boolean(value) || text.trim().length < 3} aria-label={`Search ${label.toLowerCase()}`}>
          {loading ? <CircleNotch className="spin" size={16} /> : <MagnifyingGlass size={16} weight="bold" />}
        </button>
      </div>
      <small id={`${id}-help`}>{searchError || (value ? 'Location selected.' : 'Enter a place, then press Enter to search.')}</small>
      {open && results.length > 0 && (
        <ul className="suggestions" id={`${id}-suggestions`} role="listbox">
          {results.map((result, index) => (
            <li key={`${result.lat}-${result.lng}-${index}`} role="presentation">
              <button
                id={`${id}-option-${index}`}
                type="button"
                role="option"
                aria-selected={index === activeIndex}
                className={index === activeIndex ? 'active' : ''}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => choose(result)}
              >
                {result.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
