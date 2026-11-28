/**
 * Plural rules of every interface language, picked by `Intl.PluralRules`.
 *
 * A message with plural forms lists them separated by `|`: English has
 * two (`one | other`), Russian three (`one | few | many`, as in
 * «1 запрос | 2 запроса | 5 запросов»). A rule maps a count to the index
 * of the form; a message with fewer forms than the language needs uses
 * its last form for the rest.
 */

type PluralRule = (choice: number, choicesLength: number) => number

const ORDER: Record<string, Intl.LDMLPluralRule[]> = {
  en: ['one', 'other'],
  ru: ['one', 'few', 'many'],
}

/**
 * The plural rule of a language, from its CLDR categories. Russian
 * fractions (`other`) take the `few` form: «1,5 минуты».
 */
function ruleOf(locale: string): PluralRule {
  const rules = new Intl.PluralRules(locale)
  const order = ORDER[locale] ?? ['one', 'other']

  return (choice, choicesLength) => {
    const category = rules.select(Math.abs(choice))
    const found = order.indexOf(category === 'other' && locale === 'ru' && !Number.isInteger(choice) ? 'few' : category)
    const index = found === -1 ? order.length - 1 : found

    return Math.min(index, choicesLength - 1)
  }
}

export const pluralRules: Record<string, PluralRule> = {
  en: ruleOf('en'),
  ru: ruleOf('ru'),
}

/**
 * How many plural forms a language writes in a message with a count.
 */
export function formsOf(locale: string): number {
  return ORDER[locale]?.length ?? 2
}
