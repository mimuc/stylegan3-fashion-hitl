import React, { useState, useEffect } from 'react';
import { CircularProgress, Slider } from '@mui/material';
import * as text from '../locales/en';
import { getStartPath } from './ImageRating/utils';
import { getGeneratorStatus } from './ImageRating/api';
import './Landing.css';

const CHECK_INTERVAL_MS = 2000;
const RUN = '/landing/run-';

const External = ({ href, children, ...props }) => <a href={href} target="_blank" rel="noopener noreferrer" {...props}>{children}</a>;

// Steps through the iterations of a run from the study
const ExampleRun = () => {
  const ratings = text.exampleRatings;
  const [iteration, setIteration] = useState(1);
  const current = ratings[iteration - 1];
  const isLast = iteration === ratings.length;

  // Load all pictures after the page, so that moving the slider shows them at once
  useEffect(() => {
    const preload = () => ratings.forEach((row, i) => row.forEach((_, k) => { new Image().src = `${RUN}${i + 1}-${k + 1}.webp`; }));
    if (document.readyState === 'complete') { preload(); return undefined; }
    window.addEventListener('load', preload);
    return () => window.removeEventListener('load', preload);
  }, []);

  return (
    <div className="landing-run">
      <figure className="landing-target">
        <img src={`${RUN}target.webp`} alt="Target dress: white with a blue and pink floral pattern" width={300} height={300} />
        <figcaption>Target dress</figcaption>
      </figure>
      <div>
        <div className="landing-run-control">
          <Slider
            aria-label="Iteration" value={iteration} min={1} max={ratings.length} step={1} marks
            onChange={(_, value) => setIteration(value)}
            sx={{ color: '#a50f2d' }}
          />
          <p aria-live="polite">
            <strong>Iteration {iteration} of {ratings.length}</strong>
            {isLast ? 'The first dress was the final choice.' : `Average rating: ${Math.round(current.reduce((a, b) => a + b, 0) / current.length)}`}
          </p>
        </div>
        <ol className={isLast ? 'landing-dresses last' : 'landing-dresses'}>
          {current.map((rating, k) => (
            <li key={k} className={rating >= 80 ? 'liked' : undefined}>
              <img src={`${RUN}${iteration}-${k + 1}.webp`} alt={`Generated dress ${k + 1}`} width={300} height={300} />
              <span>{rating === null ? 'Final choice' : rating}</span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
};

const LinkList = ({ title, items }) => (
  <div>
    <h2>{title}</h2>
    <ul className="landing-links">
      {items.map(({ name, role, url }) => <li key={name}><External href={url}>{name}</External><span>{role}</span></li>)}
    </ul>
  </div>
);

const Landing = () => {
  const [status, setStatus] = useState("checking");
  const ready = status === "success";

  // Ask until the image generator is ready
  useEffect(() => {
    let timeoutId;
    let active = true;
    const check = async () => {
      const newStatus = await getGeneratorStatus();
      if (!active) return;
      setStatus(newStatus);
      if (newStatus !== "success") timeoutId = setTimeout(check, CHECK_INTERVAL_MS);
    };
    check();
    return () => {
      active = false;
      clearTimeout(timeoutId);
    };
  }, []);

  return (
    <div className="landing">
      <div className="landing-hero">
        <div className="landing-top">
          <strong>{text.landingName}</strong>
          <nav aria-label="Page sections">
            {text.landingNav.map(({ href, text: name }) => <a key={href} href={href}>{name}</a>)}
          </nav>
        </div>
        <div className="landing-intro">
          <h1>{text.landingTitle}</h1>
          <p>{text.landingText}</p>
          <div className="landing-buttons">
            <a className="landing-button" href="#try">{text.buttonTryIt}</a>
            <External className="landing-button light" href={text.codeUrl}>{text.buttonCode}</External>
          </div>
        </div>
        <div className="landing-rail" role="img" aria-label="Eight dresses created by the image generator, hanging on a clothes rail">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
            <div key={n}>
              <svg viewBox="0 0 60 44" aria-hidden="true"><path d="M30 26V19c6-2 7-10 0-11-4 0-6 2-6 5M30 26 6 42h48z" /></svg>
              <img src={`/landing/dress${n}.webp`} alt="" />
            </div>
          ))}
        </div>
      </div>

      <section className="landing-band landing-idea">
        <h2>{text.ideaTitle}</h2>
        <div>{text.ideaText.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}</div>
      </section>

      <section id="try" className="landing-band tint">
        <h2>{text.tryTitle}</h2>
        {!ready && (
          <p className="landing-status" role="status">
            <CircularProgress size={20} color="inherit" aria-hidden="true" />
            {text.generatorStatusText[status] || text.generatorStatusText.error}
          </p>
        )}
        <div className="landing-options">
          {text.landingOptions.map(({ path, title, text: description }) => (
            <article key={path}>
              <h3>{title}</h3>
              <p>{description}</p>
              {/* href loads the page anew, so that every start gets its own uuid. Without href, the link is disabled. */}
              <a className="landing-button" href={ready ? getStartPath(path) : undefined} aria-disabled={!ready} role="link" aria-label={`${text.buttonStartText}: ${title}`}>{text.buttonStartText}</a>
            </article>
          ))}
        </div>
      </section>

      <section id="example" className="landing-band">
        <h2>{text.exampleTitle}</h2>
        <p className="landing-lead">{text.exampleText}</p>
        <ExampleRun />
      </section>

      <section id="method" className="landing-band tint">
        <h2>{text.methodTitle}</h2>
        <ol className="landing-steps">
          {text.methodSteps.map(({ title, text: description }) => <li key={title}><h3>{title}</h3><p>{description}</p></li>)}
        </ol>
        <p className="landing-lead">{text.methodRepeat}</p>
      </section>

      <section id="findings" className="landing-band dark">
        <h2>{text.findingsTitle}</h2>
        <p className="landing-lead">{text.findingsText}</p>
        <dl className="landing-numbers">
          {text.findingsNumbers.map(({ value, text: description }) => <div key={value}><dt>{value}</dt><dd>{description}</dd></div>)}
        </dl>
        <div className="landing-lists">
          {text.findingsLists.map(({ title, items }) => (
            <div key={title}><h3>{title}</h3><ul>{items.map((item) => <li key={item}>{item}</li>)}</ul></div>
          ))}
        </div>
      </section>

      <section id="team" className="landing-band landing-people">
        <LinkList title={text.teamTitle} items={text.team} />
        <LinkList title={text.resourcesTitle} items={text.resources} />
      </section>

      <footer className="landing-footer">
        <span>{text.landingName}</span>
        <External href={text.imprintUrl}>{text.imprintText}</External>
      </footer>
    </div>
  );
};

export default Landing;
