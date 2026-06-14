import { Option } from '../../types';

export function OptionsList({ options }: { options: Option[] }) {
  return (
    <div className="mt-3 flex flex-col gap-1.5">
      {options.map((opt) => (
        <div
          key={opt.label}
          className="flex items-start gap-3 px-3 py-2 rounded-md bg-gray-50 border border-gray-100"
        >
          <span className="flex-shrink-0 w-7 h-7 rounded-full bg-white border border-gray-200 flex items-center justify-center text-sm font-semibold text-gray-700">
            {opt.label}
          </span>
          <span className="text-sm text-gray-700 pt-0.5">{opt.text}</span>
        </div>
      ))}
    </div>
  );
}
