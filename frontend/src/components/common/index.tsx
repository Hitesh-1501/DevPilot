import React from 'react'

interface RepoCardProps {
  name: string
  description?: string
  url: string
}

export const RepositoryCard: React.FC<RepoCardProps> = ({ name, description, url }) => (
  <div className="rounded-lg border border-gray-200 bg-white p-4 hover:shadow-md transition">
    <h3 className="font-semibold text-gray-900">{name}</h3>
    {description && <p className="text-sm text-gray-600 mt-1">{description}</p>}
    <a href={url} className="text-blue-600 hover:underline text-sm mt-2 inline-block">
      View Repository →
    </a>
  </div>
)

export const IssueCard: React.FC<{ title: string; status: string; url: string }> = ({
  title,
  status,
  url,
}) => (
  <div className="rounded-lg border border-gray-200 bg-white p-4">
    <div className="flex items-center justify-between">
      <h3 className="font-semibold text-gray-900">{title}</h3>
      <span className={`px-2 py-1 text-xs font-medium rounded ${status === 'open' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}`}>
        {status}
      </span>
    </div>
    <a href={url} className="text-blue-600 hover:underline text-sm mt-2 inline-block">
      View Issue →
    </a>
  </div>
)
