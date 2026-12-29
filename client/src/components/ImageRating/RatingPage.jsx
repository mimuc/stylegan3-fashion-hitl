import React, { useEffect } from 'react';
import './Rating.css';

/** Title and short instruction of a page on which dresses are rated */
const RatingPage = ({ title, lead, children }) => {
  // The page before may have been scrolled down
  useEffect(() => { window.scrollTo(0, 0); }, []);

  return (
    <div className="rating">
      <div className="rating-intro">
        <h1>{title}</h1>
        {lead}
      </div>
      {children}
    </div>
  );
};

export default RatingPage;
