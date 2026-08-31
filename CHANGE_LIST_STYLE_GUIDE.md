# Change List Template Style Guide & Pattern Library

A practical guide for creating consistent and maintainable change_list.html templates in SoluVente.

---

## Template Structure

### Minimal Template (recommended for simple models)

```django
{% extends "admin/change_list.html" %}
{% load i18n admin_urls static admin_list %}

{% block content_title %}
<h1>📦 Gestion des [Modèle]</h1>
{% endblock %}

{% block search %}
<div class="search-container" style="margin-bottom: 2rem;">
  {% search_form cl %}
</div>
{% endblock %}

{% block result_list %}
<div class="table-container">
  <table class="[app]-table">
    <thead>
      <tr>
        <th style="width: 5%;">#</th>
        <th style="width: 20%;">Colonne 1</th>
        <th style="width: 20%;">Colonne 2</th>
        <th style="width: 15%;">Colonne 3</th>
        <th style="width: 10%;">Actions</th>
      </tr>
    </thead>
    <tbody>
      {% for object in cl.result_list %}
        <tr class="[app]-row">
          <td class="index">{{ forloop.counter }}</td>
          <td class="field-1">{{ object.field1 }}</td>
          <td class="field-2">{{ object.field2 }}</td>
          <td class="field-3">{{ object.field3 }}</td>
          <td class="actions">
            <div class="action-buttons">
              <a class="btn-action edit" href="{% url 'admin:[app]_[model]_change' object.pk %}" title="Modifier">✎</a>
              <a class="btn-action delete" href="{% url 'admin:[app]_[model]_delete' object.pk %}" title="Supprimer">🗑</a>
            </div>
          </td>
        </tr>
      {% empty %}
        <tr>
          <td colspan="5" style="text-align: center; padding: 2rem; color: var(--text-muted);">
            Aucun [modèle] trouvé
          </td>
        </tr>
      {% endfor %}
    </tbody>
  </table>
</div>

<style>
  .table-container {
    background: var(--bg-secondary);
    border-radius: 0.75rem;
    border: 1px solid var(--border);
    overflow-x: auto;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    margin-bottom: 2rem;
  }

  .[app]-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.95rem;
  }

  .[app]-table thead {
    background: linear-gradient(90deg, rgba(14, 165, 233, 0.15), rgba(15, 23, 42, 0.15));
    border-bottom: 2px solid var(--primary);
  }

  .[app]-table th {
    padding: 0.9rem 1rem;
    text-align: left;
    font-weight: 600;
    color: var(--primary);
    text-transform: uppercase;
    font-size: 0.85rem;
    letter-spacing: 0.5px;
  }

  .[app]-table tbody tr {
    border-bottom: 1px solid var(--border);
    transition: all 0.2s ease;
  }

  .[app]-table tbody tr:hover {
    background: rgba(14, 165, 233, 0.08);
  }

  .[app]-table tbody td {
    padding: 0.85rem 1rem;
    color: var(--text-secondary);
    font-size: 0.9rem;
    vertical-align: middle;
  }

  .action-buttons {
    display: flex;
    gap: 0.5rem;
  }

  .btn-action {
    display: inline-flex;
    text-decoration: none;
    font-size: 1.1rem;
    cursor: pointer;
    transition: 0.2s ease;
    padding: 0.25rem;
  }

  .btn-action:hover {
    color: var(--primary);
    transform: scale(1.15);
  }
</style>
{% endblock %}
```

---

## CSS Design Patterns

### 1. Standard Colors & Spacing

```css
/* Primary brand color */
var(--primary): #0ea5e9  /* Sky Blue */

/* Backgrounds */
var(--bg-primary): white/near-white
var(--bg-secondary): light gray (#f5f5f5)
var(--bg-tertiary): medium gray (#e0e0e0)

/* Text colors */
var(--text-primary): #212121
var(--text-secondary): #616161
var(--text-muted): #bdbdbd

/* Borders */
var(--border): #e0e0e0

/* Standard spacing */
margin-bottom: 2rem (between major sections)
margin-bottom: 1.5rem (between subsections)
padding: 1rem (content padding)
padding: 0.9rem 1rem (table cells)
gap: 0.5rem (flex gaps)
gap: 0.75rem (larger flex gaps)
```

### 2. Header Pattern

```django
{% block content_title %}
<h1>🔐 Emoji + Title Here</h1>
{% endblock %}
```

**Common Emojis:**
- 📥 Imports/Purchases: achats
- 👥 People/Management: clients, vendeurs, users
- 🔐 Security/Auth: codes, permissions, groups
- 🛒 Sales/Commerce: ventes
- 💰 Finance: tresorerie
- 📊 Accounting: comptabilite

### 3. Search Container

```django
{% block search %}
<div class="search-container" style="margin-bottom: 2rem;">
  {% search_form cl %}
</div>
{% endblock %}
```

**Always:**
- Use `.search-container` class
- Include `style="margin-bottom: 2rem;"`
- Use Django's `{% search_form cl %}` tag

### 4. Badge System

```django
<!-- Status Badge -->
<span class="badge badge-status">Active</span>
<span class="badge status-badge status-active">✓ Actif</span>
<span class="badge status-badge status-inactive">✗ Inactif</span>
<span class="badge status-badge status-suspended">⊘ Suspendu</span>

<!-- Type Badge -->
<span class="badge badge-payment">Comptant</span>
<span class="badge badge-commission">15%</span>
<span class="badge badge-default">—</span>

<!-- Count Badge -->
<span class="badge badge-count">5 items</span>
```

**CSS Pattern:**
```css
.badge {
  display: inline-block;
  padding: 0.35rem 0.75rem;
  border-radius: 4px;
  font-size: 0.85rem;
  font-weight: 600;
  background: var(--primary);
  color: white;
}

.status-badge.status-active {
  background: #4caf50;  /* Green */
}

.status-badge.status-inactive {
  background: #f44336;  /* Red */
}

.badge-payment {
  background: #2196f3;  /* Blue */
}
```

### 5. Amount Formatting

```django
<!-- Positive amount (green) -->
<span class="amount positive">+1,500 FCFA</span>

<!-- Negative amount (red) -->
<span class="amount negative">-500 FCFA</span>

<!-- Using filters -->
<span class="amount {% if object.montant >= 0 %}positive{% else %}negative{% endif %}">
  {{ object.montant|floatformat:0 }} FCFA
</span>
```

**CSS Pattern:**
```css
.amount {
  font-weight: 600;
}

.amount.positive {
  color: #4caf50;  /* Green */
}

.amount.negative {
  color: #f44336;  /* Red */
}
```

### 6. Email Links

```django
<a href="mailto:{{ object.email }}">{{ object.email }}</a>
```

### 7. Code/Technical Display

```django
<code style="background: var(--bg-secondary); padding: 0.3rem 0.6rem; border-radius: 3px;">
  {{ object.code }}
</code>
```

### 8. Empty State Message

```django
{% empty %}
<tr>
  <td colspan="5" style="text-align: center; padding: 2rem; color: var(--text-muted);">
    Aucun [modèle] trouvé
  </td>
</tr>
{% endfor %}
```

**Rules:**
- `colspan="N"` = number of columns
- Always centered text
- Always use `color: var(--text-muted);`
- Always use `padding: 2rem;`

### 9. Table Column Width Distribution

```html
<th style="width: 5%;">#</th>
<th style="width: 20%;">Primary Field</th>
<th style="width: 20%;">Secondary Field</th>
<th style="width: 15%;">Tertiary Field</th>
<th style="width: 20%;">Description/Extra</th>
<th style="width: 10%;">Actions</th>
<!-- Total: 100% -->
```

**Rules:**
- First column (counter): 5%
- Last column (actions): 10%
- Other columns: 15-25% depending on importance/content length
- Total must equal 100%

### 10. Action Buttons

```django
<td class="actions">
  <div class="action-buttons">
    <a class="btn-action edit" href="{% url 'admin:[app]_[model]_change' object.pk %}" title="Modifier">
      ✎
    </a>
    <a class="btn-action delete" href="{% url 'admin:[app]_[model]_delete' object.pk %}" title="Supprimer">
      🗑
    </a>
  </div>
</td>
```

**CSS Pattern:**
```css
.action-buttons {
  display: flex;
  gap: 0.5rem;
}

.btn-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  font-size: 1.1rem;
  cursor: pointer;
  transition: all 0.2s ease;
  padding: 0.25rem 0.35rem;
}

.btn-action:hover {
  color: var(--primary);
  transform: scale(1.15);
}
```

---

## Advanced Patterns

### Filter Panel (like Ventes)

```django
{% block filters %}
  {{ block.super }}
{% endblock %}

{% block result_list %}
{% if cl.has_filters %}
  <div class="filter-panel" style="margin-bottom: 1rem; padding: 0.85rem; border: 1px solid var(--border); background: var(--bg-secondary); border-radius: 0.5rem;">
    <h2 style="margin-top:0; margin-bottom:0.75rem; font-size:1rem; font-weight:600;">Filtres</h2>
    
    <!-- Date range filter -->
    <form method="get" style="display:flex; gap:0.75rem; flex-wrap:wrap; align-items:center; margin-bottom:0.75rem;">
      <label style="font-weight:600;">Du</label>
      <input type="date" name="start_date" value="{{ start_date }}" style="padding:0.35rem 0.5rem; border-radius:0.3rem; border:1px solid var(--border);" />
      <label style="font-weight:600;">Au</label>
      <input type="date" name="end_date" value="{{ end_date }}" style="padding:0.35rem 0.5rem; border-radius:0.3rem; border:1px solid var(--border);" />
      <button type="submit" class="button" style="padding:0.35rem 0.65rem; border-radius:0.3rem; border:1px solid var(--border); background: var(--primary); color:#fff;">Appliquer</button>
    </form>
    
    <!-- Standard admin filters -->
    <div class="filter-items" style="display:flex; gap:0.75rem; flex-wrap:wrap;">
      {% for spec in cl.filter_specs %}
        {% admin_list_filter cl spec %}
      {% endfor %}
      {% if cl.has_active_filters %}
        <a href="{{ cl.clear_all_filters_qs }}" class="button" style="text-decoration:none; padding:0.4rem 0.8rem; border-radius:0.4rem; border:1px solid var(--border); background: var(--bg-muted);">Effacer tous</a>
      {% endif %}
    </div>
  </div>
{% endif %}
```

### Conditional Multi-Table (like Comptabilite)

```django
{% block result_list %}
<div class="table-container">
  {% if cl.opts.model_name == 'account' %}
    <!-- Account Table -->
  {% elif cl.opts.model_name == 'journal' %}
    <!-- Journal Table -->
  {% elif cl.opts.model_name == 'banktransaction' %}
    <!-- BankTransaction Table -->
  {% endif %}
</div>
```

---

## Common Mistakes to Avoid

1. ❌ **Don't forget colspan** in empty state
   ```django
   <!-- WRONG -->
   <tr><td>Aucun résultat</td></tr>
   
   <!-- CORRECT -->
   <tr><td colspan="5">Aucun résultat</td></tr>
   ```

2. ❌ **Don't hardcode colors**
   ```css
   /* WRONG */
   background: #0ea5e9;
   
   /* CORRECT */
   background: var(--primary);
   ```

3. ❌ **Don't forget title attributes** on action buttons
   ```django
   <!-- WRONG -->
   <a class="btn-action edit">✎</a>
   
   <!-- CORRECT -->
   <a class="btn-action edit" title="Modifier">✎</a>
   ```

4. ❌ **Don't forget {% load %}** tags
   ```django
   {% load i18n admin_urls static admin_list %}
   ```

5. ❌ **Don't use custom widths** without exactly 100%
   Check all `style="width: X%;"` sum to 100%

6. ❌ **Don't forget the counter in first column**
   ```django
   <td class="index">{{ forloop.counter }}</td>
   ```

7. ❌ **Don't mix .btn-action with .btn class**
   Use `.btn-action` for inline emojis, `.btn` for styled buttons

8. ❌ **Don't forget table-container styling**
   Always wrap in `<div class="table-container">`

---

## Template Checklist

- [ ] Extends `admin/change_list.html`
- [ ] Has all `{% load %}` tags
- [ ] `{% block content_title %}` with proper emoji
- [ ] `{% block search %}` with search-container
- [ ] `{% block result_list %}` with custom table
- [ ] Table class named `.{app}-table`
- [ ] Row counter in first column (width: 5%)
- [ ] Action buttons in last column (width: 10%)
- [ ] All column widths sum to 100%
- [ ] `{% empty %}` clause with proper colspan
- [ ] Inline `<style>` with table styling
- [ ] Uses CSS variables (--primary, --bg-secondary, etc.)
- [ ] No hardcoded colors
- [ ] Proper email links with `<a href="mailto:">`
- [ ] Status/badges where appropriate
- [ ] Action button titles (title="Modifier", title="Supprimer")

---

## Testing Changes

After creating/modifying a change_list template:

1. **Visual check** in Django admin at `/admin/[app]/[model]/`
2. **Responsive check** - resize browser to test mobile view
3. **Empty state** - check what happens with 0 results
4. **Color contrast** - ensure readable text on badges/buttons
5. **Hover effects** - test row hover, button hover
6. **Print view** - ensure table structure is printable

---

## Performance Considerations

1. **Avoid N+1 queries** - prefetch related objects in ModelAdmin.get_queryset()
2. **Limit displayed rows** - use `list_per_page` in ModelAdmin
3. **Optimize for mobile** - use overflow-x: auto for wide tables
4. **Lazy CSS** - inline CSS is acceptable but keep under 100 lines

---

## Resources

- Base template: [admin/change_list.html](admin/change_list.html)
- Full analysis: [TEMPLATE_CHANGE_LIST_ANALYSIS.md](TEMPLATE_CHANGE_LIST_ANALYSIS.md)
- Examples by app: See `templates/admin/[app]/change_list.html`
