import React, { cloneElement, useEffect, useRef, useState } from 'react';
import { Alert, Button } from '@mui/material';
import { getQuestionnaire, saveQuestionnaire } from '../ImageRating/api';
import * as text from '../../locales/en';
import Question, { namesOf } from './Question';
import './Questionnaire.css';

/** Lines that start with "•" become a list, and lines such as "1. Purpose" without a full stop a heading. */
const PageText = ({ lines }) => {
  const parts = [];
  lines.forEach((line) => {
    if (!line.startsWith('• ')) parts.push(line);
    else if (Array.isArray(parts.at(-1))) parts.at(-1).push(line.slice(2));
    else parts.push([line.slice(2)]);
  });
  return parts.map((part, i) => {
    if (Array.isArray(part)) return <ul key={i}>{part.map((line) => <li key={line}>{line}</li>)}</ul>;
    return /^\d\. .*[^.]$/.test(part) ? <h2 key={i}>{part}</h2> : <p key={i}>{part}</p>;
  });
};

/** One page of questions. The server checks the answers and tells which ones are missing. */
const QuestionPage = ({ uuid, page, prolific, onDone }) => {
  const [answers, setAnswers] = useState(() => Object.fromEntries(page.items
    .filter((item) => item.from_link)
    .map((item) => [item.name, new URLSearchParams(window.location.search).get(item.from_link) || ''])));
  const [wrong, setWrong] = useState([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [declined, setDeclined] = useState(false);
  const shownAt = useRef(performance.now());
  const form = useRef(null);

  useEffect(() => { window.scrollTo(0, 0); }, [declined]);
  useEffect(() => { form.current?.querySelector('.wrong')?.scrollIntoView({ block: 'center' }); }, [wrong]);

  const set = (name, value) => {
    setAnswers((before) => ({ ...before, [name]: value }));
    setWrong((before) => before.filter((n) => n !== name));
  };

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    if (page.id === 'consent' && answers.Consent === '2') { setDeclined(true); return; }
    setSaving(true);
    try {
      await saveQuestionnaire(uuid, page.id, answers, performance.now() - shownAt.current);
      onDone();
    } catch (err) {
      setWrong(err.fields || []);
      setError(err.fields ? text.answersMissing : text.answersNotSaved);
      setSaving(false);
    }
  };

  if (declined) {
    return (
      <div className="questions">
        <h1>{text.declinedTitle}</h1>
        <p>{prolific ? text.declinedTextProlific : text.declinedText}</p>
        <div><Button variant="outlined" onClick={() => setDeclined(false)}>{text.buttonBackToConsent}</Button></div>
      </div>
    );
  }

  return (
    <form className="questions" onSubmit={submit} ref={form} noValidate>
      {page.draft && <Alert severity="warning">{text.consentDraft}</Alert>}
      <h1>{page.title}</h1>
      {page.text && (
        <div className="questions-text">
          <PageText lines={page.text} />
          {page.contacts && <p>{page.contacts.map(({ name, url }) => <a key={url} href={url} target="_blank" rel="noopener noreferrer">{name}</a>)}</p>}
          {page.id === 'consent' && <div className="questions-save"><Button variant="outlined" onClick={() => window.print()}>{text.buttonSaveConsent}</Button></div>}
        </div>
      )}
      {page.items.map((item) => (
        <Question key={item.name} item={item} answers={answers} set={set} wrong={wrong.filter((name) => namesOf(item).includes(name))} />
      ))}
      {error && <Alert severity="error">{error}</Alert>}
      <div><Button type="submit" variant="contained" disabled={saving}>{text.buttonNext}</Button></div>
    </form>
  );
};

/** Shows the questionnaires that are still open, one after the other, and then the page itself. */
const Questionnaire = ({ uuid, when, children }) => {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);

  const load = () => {
    setFailed(false);
    getQuestionnaire(uuid).then(setData).catch(() => setFailed(true));
  };
  useEffect(() => { if (uuid) load(); }, [uuid]);

  if (failed) {
    return (
      <div className="questions">
        <Alert severity="error">{text.questionsNotLoaded}</Alert>
        <div><Button variant="contained" onClick={load}>{text.buttonTryAgain}</Button></div>
      </div>
    );
  }
  if (!data) return null;

  // At the end, this includes earlier pages that were left out
  const page = data.pages.find((p) => !p.done && (when === 'after' || p.when === 'before'));
  if (page) {
    const isLast = data.pages.filter((p) => !p.done).length === 1;
    // After the last page, the server also sends the link back to Prolific
    const onDone = () => (isLast ? load() : setData({ ...data, pages: data.pages.map((p) => (p.id === page.id ? { ...p, done: true } : p)) }));
    return <QuestionPage key={page.id} uuid={uuid} page={page} prolific={data.prolific} onDone={onDone} />;
  }
  if (when === 'before') return children;
  return cloneElement(children, { completionUrl: data.completion_url, contacts: data.pages.find((p) => p.contacts)?.contacts });
};

export default Questionnaire;
