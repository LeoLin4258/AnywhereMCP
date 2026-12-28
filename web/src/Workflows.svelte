<script lang="ts">
  import { timestamp, request, type Snapshot } from './api'
  import ArrowDown from '@lucide/svelte/icons/arrow-down'
  import ArrowUp from '@lucide/svelte/icons/arrow-up'
  import X from '@lucide/svelte/icons/x'
  import Plus from '@lucide/svelte/icons/plus'
  import Play from '@lucide/svelte/icons/play'
  let {
    snapshot,
    owner,
    refresh,
  }: { snapshot: Snapshot; owner: string; refresh: () => Promise<void> } = $props()
  type Flow = Snapshot['workflows'][number]
  let name = $state(''),
    minutes = $state(0),
    steps = $state<string[]>([])
  let editing = $state(false),
    busy = $state(false),
    error = $state('')
  function edit(flow?: Flow) {
    name = flow ? flow.name + ' copy' : ''
    steps = flow ? [...flow.steps] : []
    minutes = 0
    error = ''
    editing = true
  }
  function move(i: number, by: number) {
    const [item] = steps.splice(i, 1)
    steps.splice(i + by, 0, item)
  }
  async function run(op: string, id?: number) {
    if (busy) return
    if (op === 'delete' && !confirm('Remove this workflow and schedule?')) return
    if (
      op === 'save' &&
      minutes > 0 &&
      !confirm('Run these jobs every ' + minutes + ' minutes without further approval?')
    )
      return
    busy = true
    error = ''
    try {
      await request(owner, 'workflow_' + op, id ? { id } : { name, steps, minutes })
      if (op === 'save') editing = false
      await refresh()
    } catch (e) {
      error = (e as Error).message
    } finally {
      busy = false
    }
  }
</script>

<section class="workflows-section">
  <div class="section-head">
    <h2>Workflows</h2>
    <small class="mono">{snapshot.workflows.length} registered</small>
    <button
      class="primary"
      disabled={!Object.keys(snapshot.jobs).length || editing}
      onclick={() => edit()}
    >
      <Plus size={15} />New workflow
    </button>
  </div>
  {#if error}<p role="alert">{error}</p>{/if}
  {#if editing}
    <form
      onsubmit={(e) => {
        e.preventDefault()
        void run('save')
      }}
    >
      <div class="fields">
        <label>
          Workflow name<input
            required
            maxlength="48"
            bind:value={name}
            placeholder="Release checks"
          />
        </label>
        <label>
          Repeat every (minutes)<input
            type="number"
            min="0"
            max="43200"
            required
            bind:value={minutes}
          /><small>Use 0 for manual runs.</small>
        </label>
      </div>
      <div class="inline">
        {#each Object.keys(snapshot.jobs) as job}
          <button type="button" disabled={steps.length >= 12} onclick={() => steps.push(job)}>
            <Plus size={13} />{job}
          </button>
        {/each}
      </div>
      {#each steps as step, i}
        <div class="row">
          <span class="number">{i + 1}</span>
          <div class="grow">
            <strong>{step}</strong>
            <small>{snapshot.jobs[step]?.tool ?? 'No longer registered'}</small>
          </div>
          <button
            type="button"
            disabled={!i}
            class="icon"
            aria-label={'Move step ' + (i + 1) + ' up'}
            onclick={() => move(i, -1)}
          >
            <ArrowUp size={16} />
          </button>
          <button
            type="button"
            disabled={i === steps.length - 1}
            class="icon"
            aria-label={'Move step ' + (i + 1) + ' down'}
            onclick={() => move(i, 1)}
          >
            <ArrowDown size={16} />
          </button>
          <button
            type="button"
            class="icon danger"
            aria-label={'Remove step ' + (i + 1)}
            onclick={() => steps.splice(i, 1)}
          >
            <X size={16} />
          </button>
        </div>
      {:else}<p>Add a job above to build the sequence.</p>{/each}
      <div class="actions">
        <button type="button" onclick={() => (editing = false)}>Cancel</button>
        <button disabled={!steps.length || busy} class="primary">Save workflow</button>
      </div>
    </form>
  {/if}
  {#if snapshot.workflows.length}
    <div class="ledger">
      {#each snapshot.workflows as flow}
        {const active = $derived(['running', 'stopping'].includes(flow.state))}
        <article class="entry">
          <div class="entry-head">
            <strong>{flow.name}</strong>
            <span class="tag">
              {flow.minutes ? 'Every ' + flow.minutes + ' minutes' : 'Manual'}
            </span>
            <span class={['right', 'tag', active ? 'pending' : flow.state === 'ok' ? 'approved' : '']}>
              {flow.state}
            </span>
          </div>
          <div class="entry-meta">
            {flow.last_at ? 'Last started ' + timestamp(flow.last_at) : 'No runs yet'} · {flow.steps
              .length} steps
            {flow.next_at
              ? '· Next ' + timestamp(flow.next_at)
              : flow.minutes && !active
                ? '· Schedule suspended'
                : ''}
          </div>
          <ol class="flow-steps">
            {#each flow.steps as step, i}
              <li class={{ current: i + 1 === flow.position }}><code>{step}</code></li>
            {/each}
          </ol>
          <div class="entry-actions">
            {#if active || flow.minutes}
              <button
                disabled={busy || flow.state === 'stopping'}
                onclick={() => run('stop', flow.id)}
              >
                {active ? 'Stop after step' : 'Stop schedule'}
              </button>
            {/if}
            {#if !active}
              <button class="danger" disabled={busy} onclick={() => run('delete', flow.id)}>
                Delete
              </button>
              <button disabled={editing} onclick={() => edit(flow)}>Duplicate</button>
              <button
                class="primary"
                disabled={busy || snapshot.policy.paused}
                onclick={() => run('run', flow.id)}
              >
                <Play size={13} />Run now
              </button>
            {/if}
          </div>
        </article>
      {/each}
    </div>
  {:else}
    <div class="ledger">
      <div class="entry entry-empty">
        <div class="entry-summary">
          No workflows yet. Register a job in jobs.toml, then create a workflow.
        </div>
      </div>
    </div>
  {/if}
</section>

<style>
  form {
    margin-bottom: 16px;
    padding: 16px;
    border: 1px solid var(--line);
    border-radius: 10px;
    background: var(--bg);
  }
  form .fields {
    margin-top: 0;
  }
  .workflows-section .section-head .primary {
    margin-left: 8px;
  }
  .flow-steps {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    list-style: none;
    margin: 10px 0 0;
    padding: 0;
  }
  .flow-steps li {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .flow-steps li:not(:last-child)::after {
    content: '→';
    color: var(--faint);
  }
  .flow-steps code,
  .number {
    display: inline-block;
    padding: 4px 8px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--bg);
    color: var(--text);
    font-size: 11.5px;
  }
  .flow-steps .current code,
  .number {
    border-color: var(--accent);
    background: var(--accent-tint);
    color: var(--link);
  }
</style>
