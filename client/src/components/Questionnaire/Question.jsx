import React, { useId } from 'react';
import { Slider } from '@mui/material';
import { optionalText } from '../../locales/en';
import { RED } from '../../theme';

const rowNames = (item) => item.rows.map((_, i) => (item.type === 'matrix' ? `${item.name}_${i + 1}` : `${item.name}${i + 1}`));

/** Names of all answers that belong to a question */
export const namesOf = (item) => (item.rows ? rowNames(item) : [item.name, ...(item.other ? [item.other.name] : [])]);

const Option = ({ type = 'radio', name, checked, onChange, children, ...props }) => (
  <label className="question-option"><input type={type} name={name} checked={checked} onChange={onChange} {...props} /><span>{children}</span></label>
);

/** One row of a table with a circle for every step */
const Row = ({ name, label, children, wrong }) => (
  <div className={wrong ? 'question-row wrong' : 'question-row'} role="radiogroup" aria-label={label} aria-invalid={wrong || undefined} data-name={name}>{children}</div>
);

const Question = ({ item, answers, set, wrong }) => {
  const id = useId();
  const value = answers[item.name];
  const isWrong = wrong.length > 0;
  const title = <span id={id} className="question-title">{item.text}{item.optional && <small> ({optionalText})</small>}</span>;

  if (item.type === 'matrix') {
    return (
      <section className="question question-matrix" style={{ '--steps': item.options.length }}>
        {title}
        <div className="question-head" aria-hidden="true"><span />{item.options.map((option) => <span key={option}>{option}</span>)}</div>
        {rowNames(item).map((name, i) => (
          <Row key={name} name={name} label={item.rows[i]} wrong={wrong.includes(name)}>
            <span>{item.rows[i]}</span>
            {item.options.map((option, k) => (
              <Option key={option} name={name} checked={answers[name] === String(k + 1)} onChange={() => set(name, String(k + 1))}>{option}</Option>
            ))}
          </Row>
        ))}
      </section>
    );
  }

  if (item.type === 'pairs') {
    return (
      <section className="question question-pairs">
        {title}
        {rowNames(item).map((name, i) => {
          const [left, right] = item.rows[i];
          return (
            <Row key={name} name={name} label={`${left} – ${right}`} wrong={wrong.includes(name)}>
              <span>{left}</span>
              <div>
                {Array.from({ length: item.steps }, (_, k) => (
                  <label key={k}><input type="radio" name={name} checked={answers[name] === k + 1} onChange={() => set(name, k + 1)} aria-label={`${k + 1} of ${item.steps}, from ${left} to ${right}`} /></label>
                ))}
              </div>
              <span>{right}</span>
            </Row>
          );
        })}
      </section>
    );
  }

  const className = isWrong ? 'question wrong' : 'question';
  if (item.type === 'choice' || item.type === 'choices') {
    const several = item.type === 'choices';
    const chosen = value || [];
    const toggle = (v) => {
      const next = chosen.includes(v) ? chosen.filter((x) => x !== v) : [...chosen, v];
      set(item.name, next);
      if (item.other && !next.includes(item.other.value)) set(item.other.name, '');
    };
    return (
      <section className={className} role={several ? 'group' : 'radiogroup'} aria-labelledby={id}>
        {title}
        {item.options.map((option) => (
          <Option key={option.value} type={several ? 'checkbox' : 'radio'} name={item.name}
            checked={several ? chosen.includes(option.value) : value === option.value}
            onChange={() => (several ? toggle(option.value) : set(item.name, option.value))}>{option.text}</Option>
        ))}
        {item.other && chosen.includes(item.other.value) && (
          <input type="text" maxLength={5000} aria-label={`${item.text} Own text`} value={answers[item.other.name] || ''} onChange={(e) => set(item.other.name, e.target.value)} />
        )}
      </section>
    );
  }

  if (item.type === 'slider') {
    return (
      <section className={className}>
        {title}
        <div className="question-slider">
          <Slider
            aria-labelledby={id} value={value ?? item.start} min={item.min} max={item.max} step={1} track={false}
            onChange={(_, v) => set(item.name, v)}
            // A click on the start value also counts as an answer
            onChangeCommitted={(_, v) => set(item.name, v)}
            sx={{ color: '#999999', '& .MuiSlider-rail': { opacity: 1 }, '& .MuiSlider-thumb': { color: value === undefined ? '#999999' : RED } }}
          />
          <div><span>{item.labels[0]}</span>{item.show_value && <strong>{value ?? '–'}</strong>}<span>{item.labels[1]}</span></div>
        </div>
      </section>
    );
  }

  const field = { 'aria-labelledby': id, value: value ?? '', maxLength: 5000 };
  return (
    <section className={className}>
      {title}
      {item.type === 'number' && (
        <input {...field} type="text" inputMode="numeric" className="short" onChange={(e) => set(item.name, /^\d{1,6}$/.test(e.target.value) ? Number(e.target.value) : e.target.value)} />
      )}
      {item.type === 'text' && item.long && <textarea {...field} rows={5} onChange={(e) => set(item.name, e.target.value)} />}
      {item.type === 'text' && !item.long && <input {...field} type="text" onChange={(e) => set(item.name, e.target.value)} />}
    </section>
  );
};

export default Question;
