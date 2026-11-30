const filterInput = document.querySelector('#filter-input');
const projectCount = document.querySelector('#project-count');
const projectList = document.querySelector('.project-list');
const newTitleInput = document.querySelector('#new-title');
const addProjectButton = document.querySelector('#add-project-btn');
const createProjectForm = document.querySelector('#project-create-form');
const createProjectStatus = document.querySelector('#create-project-status');
const smartCreateForm = document.querySelector('#smart-create-form');
const smartNotesInput = document.querySelector('#smart-notes');
const smartCreateButton = document.querySelector('#smart-create-btn');
const smartCreateStatus = document.querySelector('#smart-create-status');
const githubImportForm = document.querySelector('#github-import-form');
const repoOwnerInput = document.querySelector('#repo-owner');
const repoNameInput = document.querySelector('#repo-name');
const githubFetchButton = document.querySelector('#github-fetch-btn');
const githubImportStatus = document.querySelector('#github-import-status');
const githubDraftPanel = document.querySelector('#github-draft-panel');
const githubDraftContent = document.querySelector('#github-draft-content');
const githubFeedbackInput = document.querySelector('#github-feedback');
const githubRefineButton = document.querySelector('#github-refine-btn');
const githubRefineBlindButton = document.querySelector('#github-refine-blind-btn');
const githubApproveButton = document.querySelector('#github-approve-btn');
let githubSessionId = null;

function updateProjectList() {
  const query = filterInput.value.trim().toLowerCase();
  const cards = Array.from(document.querySelectorAll('.card'));
  let visibleCount = 0;
  const visibleTitles = [];

  cards.forEach((card) => {
    const text = card.textContent.toLowerCase();
    const matches = text.includes(query);

    card.classList.toggle('hidden', !matches);

    if (matches) {
      visibleCount += 1;
      const title = card.querySelector('.card-title');
      if (title) {
        visibleTitles.push(title.textContent.trim());
      }
    }
  });

  projectCount.textContent = `Showing ${visibleCount} of ${cards.length} projects`;
  console.log(visibleTitles);
}

function createProjectCard(project) {
  const card = document.createElement('article');
  card.className = 'card';
  card.dataset.projectId = project.id;

  const title = document.createElement('h3');
  title.className = 'card-title';
  title.textContent = project.title;

  const description = document.createElement('p');
  description.textContent = project.summary || project.description;

  const author = document.createElement('p');
  author.textContent = `Author: ${project.author_name}`;

  const technologies = document.createElement('p');
  technologies.textContent = project.technologies
    ? `Technologies: ${project.technologies}`
    : '';

  const likes = document.createElement('p');
  likes.append('Likes: ');

  const likeCount = document.createElement('span');
  likeCount.className = 'like-count';
  likeCount.textContent = project.likes;
  likes.append(likeCount);

  const upvoteButton = document.createElement('button');
  upvoteButton.className = 'upvote-btn';
  upvoteButton.type = 'button';
  upvoteButton.textContent = 'Upvote';

  card.append(title, description);
  if (technologies.textContent) {
    card.append(technologies);
  }
  if (project.difficulty) {
    const difficulty = document.createElement('p');
    difficulty.textContent = `Difficulty: ${project.difficulty}`;
    card.append(difficulty);
  }
  card.append(author);
  if (project.likes > 10) {
    const badge = document.createElement('span');
    badge.className = 'badge';
    badge.textContent = 'Trending';
    card.append(badge);
  }
  card.append(likes, upvoteButton);
  return card;
}

if (filterInput && projectCount && projectList) {
  filterInput.addEventListener('input', updateProjectList);
  updateProjectList();
}

document.addEventListener('click', async (event) => {
  const button = event.target.closest('.upvote-btn');
  if (!button) {
    return;
  }

  const card = button.closest('.card');
  const likeCount = card?.querySelector('.like-count');
  const projectId = card?.dataset.projectId;

  if (!likeCount || !projectId) {
    console.error('Unable to upvote: project card is missing its ID or like count.');
    return;
  }

  button.disabled = true;
  try {
    const response = await fetch(`/api/projects/${projectId}/upvote`, {
      method: 'POST',
    });
    if (!response.ok) {
      throw new Error(`Upvote request failed with status ${response.status}.`);
    }

    const result = await response.json();
    likeCount.textContent = result.likes;
  } catch (error) {
    console.error('Unable to upvote project:', error);
  } finally {
    button.disabled = false;
  }
});

if (createProjectForm && addProjectButton && newTitleInput && projectList) {
  createProjectForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    addProjectButton.disabled = true;
    createProjectStatus.textContent = '';

    try {
      const response = await fetch('/api/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitleInput.value }),
      });
      if (response.status !== 201 || !response.ok) {
        createProjectStatus.textContent = `Could not add project (HTTP ${response.status}).`;
        return;
      }

      const project = await response.json();
      projectList.append(createProjectCard(project));
      newTitleInput.value = '';
      createProjectStatus.textContent = 'Project added.';
      updateProjectList();
    } catch (error) {
      console.error('Unable to create project:', error);
      createProjectStatus.textContent = 'Could not add project. Please try again.';
    } finally {
      addProjectButton.disabled = false;
    }
  });
}

if (smartCreateForm && smartCreateButton && smartNotesInput && projectList) {
  smartCreateForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    smartCreateButton.disabled = true;
    smartCreateStatus.textContent = '';

    try {
      const response = await fetch('/api/projects/smart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ notes: smartNotesInput.value }),
      });
      if (!response.ok) {
        smartCreateStatus.textContent = `Could not create project (HTTP ${response.status}).`;
        return;
      }

      const project = await response.json();
      projectList.append(createProjectCard(project));
      smartNotesInput.value = '';
      smartCreateStatus.textContent = 'Project created.';
      updateProjectList();
    } catch (error) {
      console.error('Unable to smart-create project:', error);
      smartCreateStatus.textContent = 'Could not create project. Please try again.';
    } finally {
      smartCreateButton.disabled = false;
    }
  });
}

function renderGithubDraft(draft) {
  githubDraftContent.replaceChildren();

  const title = document.createElement('h4');
  title.className = 'draft-title';
  title.textContent = draft.title;

  const summary = document.createElement('p');
  summary.textContent = draft.summary;

  const technologies = document.createElement('p');
  technologies.textContent = `Technologies: ${(draft.technologies || []).join(', ')}`;

  const difficulty = document.createElement('p');
  difficulty.textContent = `Difficulty: ${draft.difficulty}`;

  githubDraftContent.append(title, summary, technologies, difficulty);
  githubDraftPanel.classList.remove('hidden');
}

if (githubImportForm && repoOwnerInput && repoNameInput && githubFetchButton) {
  githubImportForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    githubFetchButton.disabled = true;
    githubImportStatus.textContent = '';

    try {
      const response = await fetch('/api/projects/git-start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          owner: repoOwnerInput.value,
          repo: repoNameInput.value,
        }),
      });
      if (!response.ok) {
        githubImportStatus.textContent = `Could not fetch draft (HTTP ${response.status}).`;
        return;
      }

      const result = await response.json();
      githubSessionId = result.session_id;
      githubImportStatus.textContent = 'Draft fetched.';
      renderGithubDraft(result.draft);
    } catch (error) {
      console.error('Unable to fetch GitHub draft:', error);
      githubImportStatus.textContent = 'Could not fetch draft. Please try again.';
    } finally {
      githubFetchButton.disabled = false;
    }
  });
}

if (githubRefineButton && githubFeedbackInput) {
  githubRefineButton.addEventListener('click', async () => {
    if (!githubSessionId) {
      githubImportStatus.textContent = 'Fetch a draft first.';
      return;
    }

    githubRefineButton.disabled = true;
    try {
      const response = await fetch('/api/projects/git-refine', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: githubSessionId,
          feedback: githubFeedbackInput.value,
        }),
      });
      if (!response.ok) {
        githubImportStatus.textContent = `Could not refine draft (HTTP ${response.status}).`;
        return;
      }

      const draft = await response.json();
      githubFeedbackInput.value = '';
      githubImportStatus.textContent = 'Draft updated.';
      renderGithubDraft(draft);
    } catch (error) {
      console.error('Unable to refine GitHub draft:', error);
      githubImportStatus.textContent = 'Could not refine draft. Please try again.';
    } finally {
      githubRefineButton.disabled = false;
    }
  });
}

if (githubRefineBlindButton && githubFeedbackInput) {
  githubRefineBlindButton.addEventListener('click', async () => {
    if (!githubSessionId) {
      githubImportStatus.textContent = 'Fetch a draft first.';
      return;
    }

    githubRefineBlindButton.disabled = true;
    try {
      const response = await fetch('/api/projects/git-refine-blind', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: githubSessionId,
          feedback: githubFeedbackInput.value,
        }),
      });
      if (!response.ok) {
        githubImportStatus.textContent = `Could not refine draft without history (HTTP ${response.status}).`;
        return;
      }

      const draft = await response.json();
      githubFeedbackInput.value = '';
      githubImportStatus.textContent = 'Draft updated without history.';
      renderGithubDraft(draft);
    } catch (error) {
      console.error('Unable to refine GitHub draft without history:', error);
      githubImportStatus.textContent = 'Could not refine draft without history. Please try again.';
    } finally {
      githubRefineBlindButton.disabled = false;
    }
  });
}

if (githubApproveButton && projectList) {
  githubApproveButton.addEventListener('click', async () => {
    if (!githubSessionId) {
      githubImportStatus.textContent = 'Fetch a draft first.';
      return;
    }

    githubApproveButton.disabled = true;
    try {
      const response = await fetch('/api/projects/git-commit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: githubSessionId }),
      });
      if (!response.ok) {
        githubImportStatus.textContent = `Could not approve draft (HTTP ${response.status}).`;
        return;
      }

      const project = await response.json();
      projectList.append(createProjectCard(project));
      githubSessionId = null;
      githubDraftPanel.classList.add('hidden');
      githubImportStatus.textContent = 'Draft approved and saved.';
      updateProjectList();
    } catch (error) {
      console.error('Unable to approve GitHub draft:', error);
      githubImportStatus.textContent = 'Could not approve draft. Please try again.';
    } finally {
      githubApproveButton.disabled = false;
    }
  });
}
